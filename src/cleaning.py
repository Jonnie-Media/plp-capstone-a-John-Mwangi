"""
Reusable cleaning pipeline for the Savannah Mart capstone.

Main entry points
-----------------
quality_audit(raw)                 -> DataFrame   six-dimension data-quality audit (run on raw OR clean data)
clean_dataset(raw, ...)            -> (clean, log) clean every table, return the cleaned tables AND a cleaning log
load_to_sqlite(clean, db_path)     -> Path        write the clean tables into SQLite (+ indexes)

Every cleaning decision is recorded in the log (table, step, issue, rows affected, action, justification),
so another analyst can see exactly what changed and why.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

# ------------------------------------------------------------------ configuration
REPORTING_START = pd.Timestamp("2025-01-01")
REPORTING_END = pd.Timestamp("2025-12-31")
DATA_EXTRACT_DATE = pd.Timestamp("2026-01-05")   # date the raw extract was taken
MAX_LINE_QUANTITY = 50                           # business rule: more than 50 units on one line = entry error
MAX_DISCOUNT_PCT = 30                            # business rule: discount policy cap
PRICE_RATIO_TOLERANCE = 3                        # unit_price more than 3x (or <1/3) list price = entry error
AS_OF_DATE = pd.Timestamp("2025-12-31")          # used to compute age bands
PAYMENT_MAP = {"mpesa": "M-Pesa", "cash": "Cash", "card": "Card", "visa": "Card"}


class CleaningLog:
    """Collects one row per cleaning action."""

    COLUMNS = ["table", "step", "issue", "rows_affected", "action", "justification"]

    def __init__(self) -> None:
        self.rows: list[dict] = []

    def add(self, table, step, issue, rows_affected, action, justification) -> None:
        self.rows.append(dict(zip(self.COLUMNS, [table, step, issue, int(rows_affected), action, justification])))

    def to_frame(self) -> pd.DataFrame:
        df = pd.DataFrame(self.rows, columns=self.COLUMNS)
        df.insert(0, "step_no", range(1, len(df) + 1))
        return df


# ------------------------------------------------------------------ helpers
def pseudonymise_id(value, salt: str) -> str | None:
    """Keyed (HMAC-SHA256) one-way hash of an identifier. Same input + salt -> same key; not reversible without the salt."""
    if value is None or (isinstance(value, float) and np.isnan(value)) or pd.isna(value):
        return None
    return hmac.new(salt.encode(), str(value).strip().encode(), hashlib.sha256).hexdigest()[:12]


def _parse_dates(series: pd.Series) -> pd.Series:
    """Parse the three date formats found in the raw extract, in a fixed order (no silent day/month guessing).
    Formats: ISO YYYY-MM-DD, Kenyan DD/MM/YYYY, and DD-Mon-YYYY."""
    s = series.astype("string").str.strip()
    out = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce")
    for fmt in ("%d/%m/%Y", "%d-%b-%Y"):
        mask = out.isna() & s.notna()
        if mask.any():
            out[mask] = pd.to_datetime(s[mask], format=fmt, errors="coerce")
    return out


# ------------------------------------------------------------------ per-table cleaners
def clean_stores(df: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    df = df.copy()
    n = int((df["store_name"] != df["store_name"].str.strip()).sum())
    df["store_name"] = df["store_name"].str.strip()
    df["store_id"] = df["store_id"].str.strip().str.upper()
    log.add("stores", "standardise text", "trailing whitespace in store_name", n, "str.strip()", "Whitespace makes identical names look different in GROUP BY / joins.")
    return df.drop_duplicates("store_id").reset_index(drop=True)


def clean_products(df: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    df = df.copy()
    before = len(df)
    df = df.drop_duplicates("product_id").reset_index(drop=True)
    log.add("products", "deduplicate", "duplicate product_id rows", before - len(df), "dropped repeats (kept first)", "product_id is the primary key; repeats are exact copies.")

    n = int((df["category"] != df["category"].str.strip().str.title()).sum())
    df["category"] = df["category"].str.strip().str.title().str.replace(r"\bAnd\b", "&", regex=True)
    log.add("products", "standardise text", "inconsistent category casing", n, "strip + title-case", "'groceries' and 'Groceries' must be one category.")

    bad = df["unit_cost"] > df["list_price"]
    df.loc[bad, "unit_cost"] = np.nan
    log.add("products", "validity", "unit_cost greater than list_price", bad.sum(), "set to missing, then imputed below", "Selling every unit below cost is implausible for a catalogue item; treated as an entry error.")

    ratio = (df["unit_cost"] / df["list_price"]).groupby(df["category"]).median()
    miss = df["unit_cost"].isna()
    df["cost_imputed"] = miss
    df.loc[miss, "unit_cost"] = (df.loc[miss, "list_price"] * df.loc[miss, "category"].map(ratio)).round(2)
    log.add("products", "completeness", "missing/invalid unit_cost", miss.sum(), "imputed = list_price x category median cost ratio; flagged in cost_imputed", "Keeps products in profit analysis; flag lets analysts exclude imputed costs (sensitivity check).")
    return df


def clean_customers(df: pd.DataFrame, log: CleaningLog, salt: str) -> pd.DataFrame:
    df = df.copy()
    before = len(df)
    df = df.drop_duplicates("customer_id").reset_index(drop=True)
    log.add("customers", "deduplicate", "duplicate customer_id rows", before - len(df), "dropped repeats (kept first)", "customer_id is the primary key.")

    n = int((df["county"].notna() & (df["county"] != df["county"].str.title())).sum())
    df["county"] = df["county"].str.strip().str.title().fillna("Unknown")
    log.add("customers", "standardise text", "county in upper case / missing", n + int(0), "title-case; missing -> 'Unknown'", "Consistent labels for segmentation; unknown kept rather than dropped.")

    df["signup_date"] = _parse_dates(df["signup_date"])
    log.add("customers", "consistency", "mixed signup_date formats (ISO and DD/MM/YYYY)", int(df["signup_date"].notna().sum()), "parsed with explicit formats", "Kenyan convention is day-first; explicit formats avoid mis-parsing 03/04 as March.")

    dob = pd.to_datetime(df["date_of_birth"], errors="coerce")
    invalid = dob.isna() | (dob.dt.year < 1930) | (dob.dt.year > 2007)
    age = ((AS_OF_DATE - dob).dt.days // 365.25)
    age = age.where(~invalid)
    df["age_band"] = pd.cut(age, [17, 24, 34, 44, 54, 120], labels=["18-24", "25-34", "35-44", "45-54", "55+"]).astype("string").fillna("Unknown")
    log.add("customers", "validity", "implausible date_of_birth (before 1930 or after 2007)", invalid.sum(), "age_band = 'Unknown'", "Loyalty members must be adults; impossible ages cannot be corrected.")

    miss_tier = df["loyalty_tier"].isna()
    df["loyalty_tier"] = df["loyalty_tier"].fillna("Unknown")
    log.add("customers", "completeness", "missing loyalty_tier", miss_tier.sum(), "set to 'Unknown'", "Tier cannot be inferred reliably; keep the customer, label honestly.")

    # --- privacy: pseudonymise key, drop direct identifiers
    df["customer_key"] = df["customer_id"].map(lambda v: pseudonymise_id(v, salt))
    log.add("customers", "privacy", "direct identifiers: full_name, phone, email, exact date_of_birth, raw customer_id", len(df),
            "dropped; customer_id replaced by keyed hash 'customer_key'; DOB generalised to age_band",
            "Data minimisation: analysis needs segments, not identities (see data/README.md).")
    return df[["customer_key", "county", "signup_date", "loyalty_tier", "age_band"]]


def clean_sales(df: pd.DataFrame, log: CleaningLog, stores: pd.DataFrame, products: pd.DataFrame,
                valid_customer_ids: set, salt: str) -> pd.DataFrame:
    """`products` must already be cleaned (needs list_price, unit_cost, category)."""
    df = df.copy()

    # 1. uniqueness
    before = len(df)
    df = df.drop_duplicates().drop_duplicates("line_id").reset_index(drop=True)
    log.add("sales", "uniqueness", "duplicate order lines (same line_id)", before - len(df), "dropped repeats (kept first)", "Duplicates double-count revenue.")

    # 2. dates (consistency + timeliness)
    df["order_date"] = _parse_dates(df["order_date"])
    bad = df["order_date"].isna()
    log.add("sales", "consistency", "unparseable order_date", bad.sum(), "dropped", "Cannot place the sale in time.")
    df = df[~bad]
    future = df["order_date"] > DATA_EXTRACT_DATE
    log.add("sales", "timeliness", "order_date after the extract date (future-dated)", future.sum(), "dropped", "A sale cannot happen after the extract was taken.")
    df = df[~future]
    stale = (df["order_date"] < REPORTING_START) | (df["order_date"] > REPORTING_END)
    log.add("sales", "timeliness", "order_date outside the 2025 reporting window", stale.sum(), "dropped from analysis", "Analysis scope is calendar 2025; too few rows outside the window to analyse separately.")
    df = df[~stale]

    # 3. store key (consistency + referential integrity)
    n = int((df["store_id"] != df["store_id"].str.strip().str.upper()).sum())
    df["store_id"] = df["store_id"].str.strip().str.upper()
    log.add("sales", "consistency", "store_id in lower case / with trailing space", n, "strip + upper", "Must match stores.store_id for joins.")
    orphan = ~df["store_id"].isin(stores["store_id"])
    log.add("sales", "validity", "store_id not found in stores", orphan.sum(), "dropped", "Cannot attribute sale to a store.")
    df = df[~orphan]

    # 4. payment method
    key = df["payment_method"].astype("string").str.lower().str.replace(r"[^a-z]", "", regex=True)
    new = key.map(PAYMENT_MAP)
    changed = int((new.notna() & (new != df["payment_method"])).sum())
    miss = new.isna()
    df["payment_method"] = new.fillna("Unknown")
    log.add("sales", "consistency", "payment_method spelling variants (Mpesa, MPESA, m-pesa, Visa...)", changed, "mapped to M-Pesa / Cash / Card", "One label per payment type.")
    log.add("sales", "completeness", "missing payment_method", miss.sum(), "set to 'Unknown'", "Payment method does not affect revenue; keep the row.")

    # 5. quantity
    badq = (df["quantity"] <= 0) | (df["quantity"] > MAX_LINE_QUANTITY)
    log.add("sales", "validity", f"quantity <= 0 or > {MAX_LINE_QUANTITY}", badq.sum(), "dropped", "Zero/negative = returns or entry errors (no return flag in extract); 999 is an obvious keying error.")
    df = df[~badq]

    # 6. price (accuracy) - reference to cleaned product table
    df = df.merge(products[["product_id", "category", "list_price", "unit_cost"]], on="product_id", how="left")
    no_prod = df["list_price"].isna()
    log.add("sales", "validity", "product_id not found in products", no_prod.sum(), "dropped", "Cannot price or categorise the line.")
    df = df[~no_prod]
    miss_p = df["unit_price"].isna()
    ratio = df["unit_price"] / df["list_price"]
    wrong_p = (ratio > PRICE_RATIO_TOLERANCE) | (ratio < 1 / PRICE_RATIO_TOLERANCE)
    df.loc[miss_p | wrong_p, "unit_price"] = df.loc[miss_p | wrong_p, "list_price"]
    log.add("sales", "completeness", "missing unit_price", miss_p.sum(), "filled with product list_price", "The product catalogue holds one 2025 price per product, so list_price is the best reference.")
    log.add("sales", "accuracy", f"unit_price more than {PRICE_RATIO_TOLERANCE}x away from list_price (decimal-point errors)", wrong_p.sum(), "replaced with list_price", "A 10x price on a bag of flour is a keying error, not a real sale.")

    # 7. discount
    badd = (df["discount_pct"] < 0) | (df["discount_pct"] > MAX_DISCOUNT_PCT) | df["discount_pct"].isna()
    log.add("sales", "validity", f"discount_pct negative or above the {MAX_DISCOUNT_PCT}% policy cap", badd.sum(), "dropped", "Cannot know the true discount; imputing would bias the discount KPIs central to this analysis.")
    df = df[~badd]

    # 8. customer key (referential integrity + privacy)
    cid = df["customer_id"].astype("string").str.strip()
    walk_in = cid.isna()
    orphan_c = cid.notna() & ~cid.isin(valid_customer_ids)
    df["customer_status"] = np.select([walk_in, orphan_c], ["walk_in", "unverified"], default="member")
    df["customer_key"] = [pseudonymise_id(v, salt) if s == "member" else None for v, s in zip(cid, df["customer_status"])]
    log.add("sales", "validity", "customer_id not found in customers (orphan keys)", orphan_c.sum(), "customer_key = NULL, customer_status = 'unverified' (excluded from member vs walk-in comparisons)", "Row is a valid sale, but membership cannot be verified.")
    log.add("sales", "privacy", "raw customer_id in sales", len(df), "replaced by keyed hash customer_key", "Same pseudonym as the customers table so joins still work.")

    # 9. derived measures
    df["gross_revenue"] = (df["quantity"] * df["unit_price"]).round(2)
    df["discount_amount"] = (df["gross_revenue"] * df["discount_pct"] / 100).round(2)
    df["net_revenue"] = (df["gross_revenue"] - df["discount_amount"]).round(2)
    df["cogs"] = (df["quantity"] * df["unit_cost"]).round(2)
    df["gross_profit"] = (df["net_revenue"] - df["cogs"]).round(2)
    df["order_date"] = df["order_date"].dt.strftime("%Y-%m-%d")  # ISO text: SQLite-friendly
    df["order_month"] = df["order_date"].str[:7]
    df["quarter"] = pd.PeriodIndex(df["order_date"], freq="D").quarter.map(lambda q: f"Q{q}")
    df["is_weekend"] = pd.to_datetime(df["order_date"]).dt.dayofweek >= 5
    log.add("sales", "derived", "calculated measures", len(df), "gross_revenue, discount_amount, net_revenue, cogs, gross_profit, order_month, quarter, is_weekend", "net_revenue = qty x unit_price x (1 - discount); gross_profit = net_revenue - qty x unit_cost.")

    cols = ["line_id", "order_id", "order_date", "order_month", "quarter", "is_weekend", "store_id", "customer_key", "customer_status",
            "product_id", "quantity", "unit_price", "discount_pct", "payment_method",
            "gross_revenue", "discount_amount", "net_revenue", "cogs", "gross_profit"]
    return df[cols].reset_index(drop=True)


# ------------------------------------------------------------------ public API
def clean_dataset(raw: dict[str, pd.DataFrame], salt: str | None = None) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """Clean all four tables. Returns ({'stores','products','customers','sales'}, cleaning_log).

    `salt` seeds the pseudonymisation hash; default comes from env var PSEUDO_SALT (a demo value is used if unset).
    """
    salt = salt or os.environ.get("PSEUDO_SALT", "savannah-mart-demo-salt")
    log = CleaningLog()
    stores = clean_stores(raw["stores"], log)
    products = clean_products(raw["products"], log)
    valid_ids = set(raw["customers"]["customer_id"].dropna().str.strip())
    customers = clean_customers(raw["customers"], log, salt)
    sales = clean_sales(raw["sales"], log, stores, products, valid_ids, salt)
    # sales discarded because the store/product/customer references are broken have been logged above.
    summary = pd.DataFrame({"table": ["sales"], "raw_rows": [len(raw["sales"])], "clean_rows": [len(sales)]})
    log.add("sales", "summary", "raw vs clean row count", len(raw["sales"]) - len(sales),
            f"{len(raw['sales']):,} raw rows -> {len(sales):,} clean rows ({len(sales)/len(raw['sales']):.1%} retained)", "Overall retention after all rules.")
    return {"stores": stores, "products": products, "customers": customers, "sales": sales}, log.to_frame()


def quality_audit(raw: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Six-dimension audit of the RAW tables: completeness, uniqueness, validity, consistency, accuracy, timeliness."""
    s, c, p, st = raw["sales"], raw["customers"], raw["products"], raw["stores"]
    res = []

    def add(dim, table, check, failing, total):
        res.append((dim, table, check, int(failing), int(total), round(100 * failing / total, 2) if total else 0.0))

    # Completeness
    add("Completeness", "sales", "missing unit_price", s["unit_price"].isna().sum(), len(s))
    add("Completeness", "sales", "missing payment_method", s["payment_method"].isna().sum(), len(s))
    add("Completeness", "customers", "missing phone", c["phone"].isna().sum(), len(c))
    add("Completeness", "customers", "missing email", c["email"].isna().sum(), len(c))
    add("Completeness", "customers", "missing county", c["county"].isna().sum(), len(c))
    add("Completeness", "customers", "missing loyalty_tier", c["loyalty_tier"].isna().sum(), len(c))
    add("Completeness", "products", "missing unit_cost", p["unit_cost"].isna().sum(), len(p))
    # Uniqueness
    add("Uniqueness", "sales", "duplicate line_id", s.duplicated("line_id").sum(), len(s))
    add("Uniqueness", "customers", "duplicate customer_id", c.duplicated("customer_id").sum(), len(c))
    add("Uniqueness", "products", "duplicate product_id", p.duplicated("product_id").sum(), len(p))
    # Validity
    add("Validity", "sales", "quantity <= 0", (s["quantity"] <= 0).sum(), len(s))
    add("Validity", "sales", f"quantity > {MAX_LINE_QUANTITY}", (s["quantity"] > MAX_LINE_QUANTITY).sum(), len(s))
    add("Validity", "sales", f"discount_pct < 0 or > {MAX_DISCOUNT_PCT}", ((s["discount_pct"] < 0) | (s["discount_pct"] > MAX_DISCOUNT_PCT)).sum(), len(s))
    dob = pd.to_datetime(c["date_of_birth"], errors="coerce")
    add("Validity", "customers", "implausible date_of_birth (<1930 or >2007)", ((dob.dt.year < 1930) | (dob.dt.year > 2007)).sum(), len(c))
    add("Validity", "products", "unit_cost > list_price", (p["unit_cost"] > p["list_price"]).sum(), len(p))
    add("Validity", "sales", "customer_id not in customers (orphan)", (s["customer_id"].notna() & ~s["customer_id"].isin(c["customer_id"])).sum(), len(s))
    # Consistency
    iso = s["order_date"].astype(str).str.match(r"^\d{4}-\d{2}-\d{2}$")
    add("Consistency", "sales", "order_date not in ISO format", (~iso).sum(), len(s))
    add("Consistency", "sales", "store_id not upper-case/trimmed", (s["store_id"] != s["store_id"].str.strip().str.upper()).sum(), len(s))
    add("Consistency", "sales", "payment_method spelling variants", (~s["payment_method"].dropna().isin(["M-Pesa", "Cash", "Card"])).sum(), len(s))
    add("Consistency", "products", "category casing variants", (p["category"] != p["category"].str.title().str.replace(r"\bAnd\b", "&", regex=True)).sum(), len(p))
    add("Consistency", "customers", "phone not in 07XXXXXXXX format", (c["phone"].dropna().str.match(r"^07\d{8}$") == False).sum(), len(c))  # noqa: E712
    # Accuracy
    merged = s.merge(p.drop_duplicates("product_id")[["product_id", "list_price"]], on="product_id", how="left")
    ratio = merged["unit_price"] / merged["list_price"]
    add("Accuracy", "sales", "unit_price >3x or <1/3 of list_price", ((ratio > 3) | (ratio < 1 / 3)).sum(), len(s))
    # Timeliness
    d = _parse_dates(s["order_date"])
    add("Timeliness", "sales", "order_date after extract date", (d > DATA_EXTRACT_DATE).sum(), len(s))
    add("Timeliness", "sales", "order_date before 2025 reporting window", (d < REPORTING_START).sum(), len(s))
    return pd.DataFrame(res, columns=["dimension", "table", "check", "failing_rows", "total_rows", "pct_failing"])


def load_to_sqlite(clean: dict[str, pd.DataFrame], db_path: str | Path = "data/processed/savannah.db") -> Path:
    """Write clean tables to SQLite (replacing any existing file) and add indexes for the SQL analysis."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    with sqlite3.connect(db_path) as con:
        for name, df in clean.items():
            out = df.copy()
            for col in out.columns:
                if pd.api.types.is_datetime64_any_dtype(out[col]):
                    out[col] = out[col].dt.strftime("%Y-%m-%d")
            out.to_sql(name, con, index=False)
        con.executescript(
            """
            CREATE INDEX idx_sales_store    ON sales(store_id);
            CREATE INDEX idx_sales_product  ON sales(product_id);
            CREATE INDEX idx_sales_customer ON sales(customer_key);
            CREATE INDEX idx_sales_month    ON sales(order_month);
            CREATE INDEX idx_sales_order    ON sales(order_id);
            """
        )
    return db_path


def load_raw(raw_dir: str | Path = "data/raw") -> dict[str, pd.DataFrame]:
    raw_dir = Path(raw_dir)
    return {n: pd.read_csv(raw_dir / f"{n}.csv") for n in ["stores", "products", "customers", "sales"]}
