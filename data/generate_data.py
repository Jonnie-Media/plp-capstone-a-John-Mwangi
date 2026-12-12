"""
Synthetic data generator for the Savannah Mart retail capstone (Track A).

Savannah Mart is a FICTIONAL Kenyan supermarket chain. All people, phone numbers and
transactions are randomly generated: no real individuals are represented.

The generator first builds a *clean* ground-truth dataset with realistic business
patterns, then deliberately injects data-quality problems (duplicates, mixed date
formats, invalid quantities, inconsistent labels, orphan keys, etc.) so that the
cleaning pipeline in src/cleaning.py has real work to do.

Usage:  python data/generate_data.py            (writes data/raw/*.csv, seed=42)
"""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
RAW_DIR = Path(__file__).resolve().parent / "raw"
N_CUSTOMERS = 6000
N_ORDERS = 15000
rng = np.random.default_rng(SEED)

# ----------------------------------------------------------------- stores
stores = pd.DataFrame(
    [
        ("S01", "Savannah Nairobi CBD", "Nairobi", "Nairobi", 2016, 1800),
        ("S02", "Savannah Westlands", "Nairobi", "Nairobi", 2018, 2200),
        ("S03", "Savannah Kasarani", "Nairobi", "Nairobi", 2019, 1500),
        ("S04", "Savannah Embakasi", "Nairobi", "Nairobi", 2020, 1700),
        ("S05", "Savannah Nyali", "Mombasa", "Coast", 2017, 1600),
        ("S06", "Savannah Kisumu Central", "Kisumu", "Western", 2018, 1400),
        ("S07", "Savannah Nakuru Town", "Nakuru", "Rift Valley", 2019, 1500),
        ("S08", "Savannah Eldoret", "Uasin Gishu", "Rift Valley", 2021, 1300),
        ("S09", "Savannah Thika Road", "Kiambu", "Central", 2020, 1600),
        ("S10", "Savannah Nyeri", "Nyeri", "Central", 2022, 1100),
        ("S11", "Savannah Kerugoya", "Kirinyaga", "Central", 2023, 900),
        ("S12", "Savannah Machakos", "Machakos", "Eastern", 2022, 1000),
    ],
    columns=["store_id", "store_name", "county", "region", "opened_year", "size_sqm"],
)

# --------------------------------------------------------------- products
catalogue = {
    "Groceries": (0.12, 0.18, 90, 900, ["Maize Flour 2kg", "Wheat Flour 2kg", "Rice Pishori 2kg", "Sugar 2kg", "Cooking Oil 1L",
        "Cooking Oil 3L", "Spaghetti 500g", "Beans 1kg", "Tea Leaves 250g", "Salt 1kg", "Tomato Paste 200g", "Cornflakes 500g"]),
    "Fresh Produce": (0.18, 0.25, 30, 300, ["Tomatoes 1kg", "Onions 1kg", "Kale Sukuma Wiki Bunch", "Potatoes 2kg", "Bananas 1kg",
        "Avocado Each", "Carrots 1kg", "Cabbage Each", "Oranges 1kg", "Mangoes 1kg", "Spinach Bunch", "Watermelon Each"]),
    "Dairy & Eggs": (0.15, 0.20, 60, 650, ["Fresh Milk 500ml", "Fresh Milk 1L", "Yoghurt 500ml", "Mala 500ml", "Butter 250g",
        "Eggs Tray of 30", "Cheddar Cheese 250g", "Margarine 500g", "UHT Milk 1L", "Cream 250ml", "Eggs Half Tray", "Ghee 500g"]),
    "Beverages": (0.20, 0.30, 40, 450, ["Soda 2L", "Soda 500ml", "Bottled Water 1.5L", "Juice 1L", "Energy Drink 330ml",
        "Instant Coffee 100g", "Ready Tea 500ml", "Malt Drink 330ml", "Cordial 750ml", "Soda 300ml", "Sparkling Water 500ml", "Drinking Chocolate 200g"]),
    "Household": (0.22, 0.30, 70, 1200, ["Laundry Soap Bar", "Washing Powder 1kg", "Dish Soap 750ml", "Toilet Paper 10 Pack", "Bleach 1L",
        "Floor Cleaner 1L", "Matchbox Pack", "Charcoal Bag", "Sponge Pack", "Garbage Bags Roll", "Insecticide Spray", "Light Bulb LED"]),
    "Personal Care": (0.28, 0.38, 80, 800, ["Bathing Soap", "Toothpaste 100ml", "Body Lotion 400ml", "Deodorant Roll-on", "Shampoo 400ml",
        "Sanitary Pads 8 Pack", "Razor Pack", "Petroleum Jelly 250ml", "Hand Wash 500ml", "Toothbrush", "Hair Oil 250ml", "Baby Diapers 30 Pack"]),
    "Bakery": (0.30, 0.40, 40, 350, ["White Bread 400g", "Brown Bread 400g", "Mandazi Pack", "Chapati Pack of 5", "Scones Pack",
        "Cake Slice", "Doughnuts Pack", "Samosa Pack of 4", "Buns Pack of 6", "Birthday Cake Small", "Cookies Pack", "Croissant Each"]),
    "Electronics & Mobile": (0.08, 0.14, 150, 3500, ["Phone Charger USB", "Earphones Wired", "Power Bank 10000mAh", "Torch Rechargeable", "Extension Cable 4-way",
        "AA Batteries 4 Pack", "USB Flash Drive 32GB", "Phone Case Universal", "Bluetooth Speaker Mini", "Solar Lamp", "Airtime Voucher 100", "Memory Card 64GB"]),
}
rows, pid = [], 1
for cat, (m_lo, m_hi, p_lo, p_hi, names) in catalogue.items():
    for name in names:
        price = round(float(np.exp(rng.uniform(np.log(p_lo), np.log(p_hi)))) / 5) * 5
        margin = rng.uniform(m_lo, m_hi)
        rows.append((f"P{pid:03d}", name, cat, round(price * (1 - margin), 2), float(price)))
        pid += 1
products = pd.DataFrame(rows, columns=["product_id", "product_name", "category", "unit_cost", "list_price"])

# -------------------------------------------------------------- customers
first = ["Wanjiku", "Kamau", "Achieng", "Otieno", "Njeri", "Mwangi", "Akinyi", "Kiprop", "Chebet", "Mutua", "Wambui", "Omondi",
         "Nyambura", "Kariuki", "Atieno", "Kiplagat", "Muthoni", "Odhiambo", "Wairimu", "Kipchoge", "Naliaka", "Mumbi", "Barasa", "Zawadi"]
last = ["Kamau", "Njoroge", "Otieno", "Wafula", "Mwangi", "Ochieng", "Kimani", "Mutiso", "Cheruiyot", "Karanja", "Owino", "Ndungu",
        "Maina", "Wekesa", "Kilonzo", "Rotich", "Gitau", "Onyango", "Waweru", "Koech"]
store_w = stores["size_sqm"] / stores["size_sqm"].sum()
cust_county = rng.choice(stores["county"], N_CUSTOMERS, p=store_w)
tier = rng.choice(["Bronze", "Silver", "Gold"], N_CUSTOMERS, p=[0.55, 0.30, 0.15])
birth_year = np.clip(rng.normal(1989, 11, N_CUSTOMERS).round(), 1950, 2007).astype(int)
signup = pd.to_datetime("2022-01-01") + pd.to_timedelta(rng.integers(0, 1460, N_CUSTOMERS), unit="D")
customers = pd.DataFrame({
    "customer_id": [f"C{i:05d}" for i in range(1, N_CUSTOMERS + 1)],
    "full_name": [f"{rng.choice(first)} {rng.choice(last)}" for _ in range(N_CUSTOMERS)],
    "phone": ["07" + str(rng.integers(10000000, 99999999)) for _ in range(N_CUSTOMERS)],
    "email": [f"user{i}@example.com" for i in range(1, N_CUSTOMERS + 1)],
    "date_of_birth": [f"{y}-{rng.integers(1,13):02d}-{rng.integers(1,28):02d}" for y in birth_year],
    "county": cust_county,
    "signup_date": signup.strftime("%Y-%m-%d"),
    "loyalty_tier": tier,
})

# ----------------------------------------------------------------- orders
days = pd.date_range("2025-01-01", "2025-12-31")
month_w = {1: .88, 2: .92, 3: .97, 4: .95, 5: .98, 6: .98, 7: 1.0, 8: 1.0, 9: 1.02, 10: 1.05, 11: 1.12, 12: 1.38}
dow_w = {0: .85, 1: .85, 2: .9, 3: .95, 4: 1.2, 5: 1.45, 6: 1.15}
dw = np.array([month_w[d.month] * dow_w[d.dayofweek] for d in days])
order_date = rng.choice(days, N_ORDERS, p=dw / dw.sum())
store_idx = rng.choice(len(stores), N_ORDERS, p=store_w)
order_store = stores["store_id"].to_numpy()[store_idx]
is_member = rng.random(N_ORDERS) < 0.45
cust_pop = rng.gamma(1.2, 1.0, N_CUSTOMERS); cust_pop /= cust_pop.sum()
order_cust = np.where(is_member, rng.choice(customers["customer_id"], N_ORDERS, p=cust_pop), None)
tier_of = customers.set_index("customer_id")["loyalty_tier"]
order_tier = pd.Series(order_cust).map(tier_of).to_numpy()
n_lines = np.where(is_member, 1 + rng.poisson(4.2, N_ORDERS), 1 + rng.poisson(2.6, N_ORDERS))
n_lines = np.where(order_tier == "Gold", n_lines + rng.poisson(1.0, N_ORDERS), n_lines).clip(1, 18)
pay = rng.choice(["M-Pesa", "Cash", "Card"], N_ORDERS, p=[0.58, 0.27, 0.15])
orders = pd.DataFrame({
    "order_id": [f"O{i:06d}" for i in range(1, N_ORDERS + 1)], "order_date": pd.to_datetime(order_date),
    "store_id": order_store, "customer_id": order_cust, "payment_method": pay, "n_lines": n_lines, "tier": order_tier,
})

# ------------------------------------------------------------ order lines
lines = orders.loc[orders.index.repeat(orders["n_lines"])].reset_index(drop=True)
pop = rng.gamma(1.0, 1.0, len(products))
pop = pop * np.where(products["category"] == "Electronics & Mobile", 0.2, 1.0)  # electronics are bought less often than staples
pop /= pop.sum()
lines["product_id"] = rng.choice(products["product_id"], len(lines), p=pop)
lines = lines.merge(products[["product_id", "category", "list_price"]], on="product_id", how="left")
lam = np.where(lines["category"].isin(["Fresh Produce", "Groceries"]), 1.0, 0.5)
qty = 1 + rng.poisson(lam)
lines["quantity"] = np.where(lines["category"] == "Electronics & Mobile", 1, qty)
lines["unit_price"] = lines["list_price"]
tier_disc = lines["tier"].map({"Bronze": 2.0, "Silver": 5.0, "Gold": 8.0}).fillna(0.0)
h2 = lines["order_date"].dt.month >= 7
promo_p = np.where(h2, 0.22, 0.08) + np.where(lines["store_id"].isin(["S09", "S11"]), 0.10, 0.0)
promo = np.where(rng.random(len(lines)) < promo_p, rng.choice([5, 10, 15, 20], len(lines), p=[.35, .35, .2, .1]), 0)
lines["discount_pct"] = (tier_disc + promo).clip(0, 30)
lines["line_id"] = [f"L{i:07d}" for i in range(1, len(lines) + 1)]
sales = lines[["line_id", "order_id", "order_date", "store_id", "customer_id", "product_id",
               "quantity", "unit_price", "discount_pct", "payment_method"]].copy()

# ------------------------------------------------- inject quality problems
def pick(n_frac, size):
    return rng.choice(size, int(size * n_frac), replace=False)

# --- sales
s = sales.copy()
s["order_date"] = s["order_date"].dt.strftime("%Y-%m-%d")
idx = pick(0.10, len(s)); s.loc[idx, "order_date"] = pd.to_datetime(s.loc[idx, "order_date"]).dt.strftime("%d/%m/%Y")
idx = pick(0.05, len(s)); s.loc[idx, "order_date"] = pd.to_datetime(s.loc[idx, "order_date"], format="mixed", dayfirst=True).dt.strftime("%d-%b-%Y")
idx = pick(0.003, len(s)); s.loc[idx, "order_date"] = "2026-" + s.loc[idx, "order_date"].str[5:10].where(s.loc[idx, "order_date"].str[4] == "-", "03-15")  # future dates (timeliness)
idx = pick(0.004, len(s)); s.loc[idx, "order_date"] = "2024-12-" + rng.integers(10, 31, len(idx)).astype(str)  # stale / outside window
idx = pick(0.05, len(s)); s.loc[idx, "store_id"] = s.loc[idx, "store_id"].str.lower().str.cat(np.where(rng.random(len(idx)) < .5, " ", ""))
idx = pick(0.006, len(s)); s.loc[idx, "quantity"] = rng.choice([0, -1, -2], len(idx))
idx = pick(0.001, len(s)); s.loc[idx, "quantity"] = 999
idx = pick(0.004, len(s)); s.loc[idx, "unit_price"] = s.loc[idx, "unit_price"] * 10
idx = pick(0.003, len(s)); s.loc[idx, "discount_pct"] = rng.choice([-5, 120, 150], len(idx))
idx = pick(0.02, len(s)); s.loc[idx, "payment_method"] = np.nan
idx = pick(0.06, len(s)); s.loc[idx, "payment_method"] = rng.choice(["Mpesa", "MPESA", "m-pesa", "cash", "CASH", "card", "Visa"], len(idx))
idx = pick(0.002, len(s)); s.loc[idx, "customer_id"] = "C" + rng.integers(90000, 99999, len(idx)).astype(str)  # orphan keys
idx = pick(0.01, len(s)); s.loc[idx, "unit_price"] = np.nan
s = pd.concat([s, s.sample(frac=0.015, random_state=SEED)], ignore_index=True)  # duplicates
s = s.sample(frac=1, random_state=SEED).reset_index(drop=True)

# --- customers
c = customers.copy()
idx = pick(0.40, len(c)); c.loc[idx, "phone"] = "+254" + c.loc[idx, "phone"].str[1:]
idx = pick(0.10, len(c)); c.loc[idx, "phone"] = c.loc[idx, "phone"].str.replace(r"^\+?254", "254 ", regex=True)
c.loc[pick(0.03, len(c)), "phone"] = np.nan
c.loc[pick(0.15, len(c)), "email"] = np.nan
c.loc[pick(0.04, len(c)), "county"] = c.loc[:, "county"].str.upper()
c.loc[pick(0.02, len(c)), "county"] = np.nan
idx = pick(0.005, len(c)); c.loc[idx, "date_of_birth"] = rng.choice(["1890-01-01", "2031-06-15", "1900-05-05"], len(idx))
idx = pick(0.1, len(c)); c.loc[idx, "signup_date"] = pd.to_datetime(c.loc[idx, "signup_date"]).dt.strftime("%d/%m/%Y")
c.loc[pick(0.02, len(c)), "loyalty_tier"] = np.nan
c = pd.concat([c, c.sample(frac=0.02, random_state=SEED)], ignore_index=True)

# --- products
p = products.copy()
idx = pick(0.08, len(p)); p.loc[idx, "category"] = p.loc[idx, "category"].str.lower()
p.loc[pick(0.04, len(p)), "unit_cost"] = np.nan
idx = pick(0.03, len(p)); p.loc[idx, "unit_cost"] = p.loc[idx, "list_price"] * 1.4  # cost above price: invalid
p = pd.concat([p, p.sample(3, random_state=SEED)], ignore_index=True)

# --- stores
st = stores.copy()
st["store_name"] = st["store_name"] + np.where(rng.random(len(st)) < .3, "  ", "")

RAW_DIR.mkdir(parents=True, exist_ok=True)
s.to_csv(RAW_DIR / "sales.csv", index=False)
c.to_csv(RAW_DIR / "customers.csv", index=False)
p.to_csv(RAW_DIR / "products.csv", index=False)
st.to_csv(RAW_DIR / "stores.csv", index=False)
print({k: len(v) for k, v in {"sales": s, "customers": c, "products": p, "stores": st}.items()})
