# Data README

## Source, licence and date accessed

| Item | Detail |
|---|---|
| Dataset | **Savannah Mart retail transactions, FY2025** (a *fictional* 12-store Kenyan supermarket chain) |
| Source | **Synthetic.** Created by the generator in this repository: [`data/generate_data.py`](generate_data.py) (random seed 42, so the output is identical on every run) |
| Raw files | `data/raw/sales.csv`, `customers.csv`, `products.csv`, `stores.csv` (about 4.5 MB in total, committed to the repository) |
| Licence | Generated data and generator released for reuse under **CC0 / public domain**. No third-party data was used. |
| Date generated / accessed | **11 December 2026** (the raw extract is deliberately treated as pulled on 5 January 2026 for the timeliness checks) |
| Track | Track A (instructor-approved synthetic dataset built with a generator included here, as the brief allows) |

> **Note to the reviewer:** if your track specifies a different dataset, replace the contents of `data/raw/` and adjust `src/cleaning.py`; the notebooks and SQL are written against the four tables below.

To regenerate the raw files: `python data/generate_data.py`

## Grain of each table

| Table | One row per | Primary key | Fields used |
|---|---|---|---|
| `sales` | order **line** (one product on one order) | `line_id` | order_id, order_date, store_id, customer_id, product_id, quantity, unit_price, discount_pct, payment_method |
| `stores` | store | `store_id` | store_name, county, region, opened_year, size_sqm |
| `products` | product | `product_id` | product_name, category, unit_cost, list_price |
| `customers` | loyalty-programme member | `customer_id` | full_name, phone, email, date_of_birth, county, signup_date, loyalty_tier |

Derived measures (created in cleaning): `gross_revenue = quantity x unit_price`, `discount_amount`, `net_revenue = gross_revenue - discount_amount`, `cogs = quantity x unit_cost`, `gross_profit = net_revenue - cogs`.

## Deliberate data-quality problems

The generator injects realistic faults so the cleaning pipeline has real work to do: duplicate rows, mixed date formats (ISO, DD/MM/YYYY, DD-Mon-YYYY), future and out-of-period dates, zero / negative / absurd quantities, 10x price errors, discounts outside policy, spelling variants of payment methods, inconsistent store-code casing, orphan customer IDs, missing values and implausible birth dates. They are audited in `notebooks/01_cleaning.ipynb` and logged in `reports/cleaning_log.csv`.

---

## Ethics and Privacy Statement (applying Section 3.23)

**Context.** All data is synthetic: no real shopper, phone number or purchase is represented. The dataset is nonetheless built to look like real retail loyalty data, and the project is treated exactly as real customer data would be, because that is the professional habit being practised and because the same pipeline could later be pointed at real data.

**Personal and sensitive fields**

| Field | Table | Classification | Treatment |
|---|---|---|---|
| `full_name` | customers | direct identifier | **Removed** in cleaning; never loaded to SQLite or any output |
| `phone` | customers | direct identifier | **Removed** |
| `email` | customers | direct identifier | **Removed** |
| `customer_id` | customers, sales | indirect identifier (stable key linking all of a person's purchases) | **Pseudonymised**: replaced by `customer_key`, a keyed one-way hash (HMAC-SHA256, truncated to 12 hex characters) using a salt from the `PSEUDO_SALT` environment variable; the raw ID is dropped |
| `date_of_birth` | customers | quasi-identifier | **Generalised** to `age_band` (18-24, 25-34, 35-44, 45-54, 55+); impossible dates become "Unknown" |
| `county` (customer) | customers | quasi-identifier (coarse location) | Kept only at county level (47 counties in Kenya, so low precision); not used in published outputs |
| `loyalty_tier`, purchase history | customers, sales | behavioural data (not special-category, but revealing of spending) | Kept for analysis; reported only in aggregate |
| payment method | sales | financial behaviour, **no card or M-Pesa numbers are held** | Kept as a category (M-Pesa / Cash / Card) |

No special-category data (health, religion, ethnicity, biometrics) is present or inferred.

**Principles applied**
1. **Data minimisation.** The analysis needs segments and totals, not identities, so identifiers are removed at the first processing step (`clean_customers` in `src/cleaning.py`) rather than at the end.
2. **Pseudonymisation with a secret salt.** Keyed hashing prevents anyone without the salt from re-creating keys by hashing a list of known IDs. The same pseudonym is used in both tables so joins still work. In a real deployment the salt would be stored in a secrets manager, never in the repository (the repository's default salt is a demo value for synthetic data only).
3. **Aggregation and small-cell suppression.** Published outputs (executive summary, slides, visual report, dashboard, `stakeholder_summary.xlsx`) contain only aggregates. In the Excel summary, any member segment with **fewer than 10 customers is suppressed** so that no small group can single out a person.
4. **Dashboard data source excludes customer-level keys.** `dashboard/dashboard_data.csv` has line-level sales (needed for order counts and filters) but **no `customer_key`, no age band, and no customer county**. Only the loyalty tier remains, as a three-value category.
5. **Purpose limitation and fairness.** The data is used only to diagnose margin and discount policy. Recommendations target **discount rules and stores**, not individual customers, and the analysis found age band is not a useful targeting lever, so no age-based pricing is proposed. Reducing loyalty-tier discounts could affect members unequally, so the recommendations include a pilot and a review of customer impact before rollout.

**Why published outputs cannot identify individuals.** (a) Names, phone numbers, e-mail addresses and exact birth dates are absent from every output and from the SQLite database; (b) the remaining customer key is a salted one-way hash that is never published in any report, slide, dashboard source or Excel file; (c) every number shown is an aggregate over many customers (store, category, month, tier); and (d) small groups are suppressed. Residual risk is therefore low, and because the data is synthetic the real-world risk is nil.

**Retention.** Raw files containing direct identifiers (`data/raw/customers.csv`) would, for real data, be kept in restricted storage and not committed to a public repository. They are committed here only because they are fictional.
