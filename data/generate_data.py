"""
Phase 1 - Data Generator
Generates:
1. data/sales_history.csv (300 synthetic retail rows)
2. docs/*.md (5 retail policy and planning documents)
All files share the exact same stores, products, categories, suppliers, and promotions.
"""

import csv
import os
import random

# Always generate from the project root directory
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DOCS_DIR = os.path.join(BASE_DIR, "docs")

# Shared Retail World Constants
STORES = {
    "S01": {"name": "Cairo Downtown", "traffic_factor": 1.30},
    "S02": {"name": "Maadi", "traffic_factor": 1.10},
    "S03": {"name": "Nasr City", "traffic_factor": 1.20},
    "S04": {"name": "Alexandria", "traffic_factor": 1.15},
    "S05": {"name": "Giza", "traffic_factor": 1.00},
}

PRODUCTS = {
    "P01": {"name": "Wireless Earbuds", "category": "Electronics", "supplier": "TechSource EG", "base_price": 1200.0, "base_units": 28},
    "P02": {"name": "Smart Watch", "category": "Electronics", "supplier": "TechSource EG", "base_price": 2500.0, "base_units": 18},
    "P03": {"name": "Bluetooth Speaker", "category": "Electronics", "supplier": "TechSource EG", "base_price": 1800.0, "base_units": 22},
    "P04": {"name": "Air Fryer", "category": "Home Appliances", "supplier": "Nile Appliances", "base_price": 3500.0, "base_units": 15},
    "P05": {"name": "Electric Kettle", "category": "Home Appliances", "supplier": "Nile Appliances", "base_price": 900.0, "base_units": 30},
    "P06": {"name": "Coffee Maker", "category": "Home Appliances", "supplier": "Nile Appliances", "base_price": 2800.0, "base_units": 16},
    "P07": {"name": "Orange Juice Pack", "category": "Beverages", "supplier": "Delta Drinks", "base_price": 120.0, "base_units": 95},
    "P08": {"name": "Sparkling Water Case", "category": "Beverages", "supplier": "Delta Drinks", "base_price": 150.0, "base_units": 85},
}

# Eligible discount percentages per category (matching our promo rules)
CATEGORY_DISCOUNTS = {
    "Electronics": [10.0, 15.0, 20.0, 30.0],       # PROMO10, BUNDLE15, PROMO20, CLEARANCE30
    "Home Appliances": [10.0, 20.0, 30.0],         # PROMO10, PROMO20, CLEARANCE30
    "Beverages": [10.0, 15.0],                     # PROMO10, BUNDLE15 (max 15% due to margin rule)
}


def generate_sales_csv():
    """Creates data/sales_history.csv with 300 realistic synthetic rows."""
    os.makedirs(DATA_DIR, exist_ok=True)
    csv_path = os.path.join(DATA_DIR, "sales_history.csv")

    random.seed(42)  # Fixed seed so every teammate gets the exact same dataset

    store_ids = list(STORES.keys())
    product_ids = list(PRODUCTS.keys())

    rows = []
    for _ in range(300):
        store_id = random.choice(store_ids)
        product_id = random.choice(product_ids)
        product = PRODUCTS[product_id]
        category = product["category"]
        month = random.randint(1, 12)

        # Price has a small +/- 5% variation around the product's base price
        price = round(product["base_price"] * random.uniform(0.95, 1.05), 2)

        # Holiday flag: higher chance in peak holiday months (3, 4, 11, 12)
        if month in [3, 4, 11, 12]:
            holiday = random.choices([0, 1], weights=[0.3, 0.7])[0]
        else:
            holiday = random.choices([0, 1], weights=[0.85, 0.15])[0]

        # Promotion flag and discount percentage
        promo_active = random.choices([0, 1], weights=[0.55, 0.45])[0]
        if promo_active == 1:
            discount_pct = random.choice(CATEGORY_DISCOUNTS[category])
        else:
            discount_pct = 0.0

        # Calculate realistic units sold based on store traffic, season, holiday, and discount
        units = product["base_units"] * STORES[store_id]["traffic_factor"]

        # Seasonal demand boosts
        if category == "Beverages" and month in [6, 7, 8]:
            units *= 1.35
        if category in ["Electronics", "Home Appliances"] and month in [11, 12]:
            units *= 1.30
        if category == "Home Appliances" and month in [3, 4]:
            units *= 1.25

        # Holiday and discount boosts
        if holiday == 1:
            units *= 1.20
        if promo_active == 1:
            units *= (1.0 + (discount_pct * 0.018))

        # Add slight random noise (+/- 8%)
        units_sold = max(1, int(round(units * random.uniform(0.92, 1.08))))

        # Final revenue after applying the discount
        effective_price = price * (1.0 - discount_pct / 100.0)
        sales_revenue = round(units_sold * effective_price, 2)

        rows.append({
            "store_id": store_id,
            "product_id": product_id,
            "category": category,
            "month": month,
            "price": price,
            "promo_active": promo_active,
            "discount_pct": discount_pct,
            "holiday": holiday,
            "units_sold": units_sold,
            "sales_revenue": sales_revenue,
        })

    fieldnames = [
        "store_id", "product_id", "category", "month", "price",
        "promo_active", "discount_pct", "holiday", "units_sold", "sales_revenue",
    ]
    with open(csv_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} rows -> {csv_path}")


def generate_policy_docs():
    """Creates 5 short, concrete Markdown policy documents in docs/."""
    os.makedirs(DOCS_DIR, exist_ok=True)

    docs = {
        "promotion_policy.md": """# Retail Promotion Policy (2026)

## Approved Promotion Codes
All retail stores (S01 Cairo Downtown, S02 Maadi, S03 Nasr City, S04 Alexandria, S05 Giza) must only use the four official promotion codes below:

1. **PROMO10 (10% Off Standard Discount)**:
   - Eligible Categories: Electronics, Home Appliances, and Beverages.
   - Eligible Products: P01, P02, P03, P04, P05, P06, P07, P08.
   - Maximum campaign duration: 30 days.

2. **PROMO20 (20% Off Major Campaign)**:
   - Eligible Categories: Electronics and Home Appliances only. Beverages are strictly excluded.
   - Eligible Products: P01 (Wireless Earbuds), P02 (Smart Watch), P03 (Bluetooth Speaker), P04 (Air Fryer), P05 (Electric Kettle), P06 (Coffee Maker).
   - Maximum campaign duration: 21 days.

3. **BUNDLE15 (15% Multi-Item Bundle)**:
   - Eligible Categories: Selected Electronics accessories and Beverages packs.
   - Eligible Products: P01 (Wireless Earbuds), P03 (Bluetooth Speaker), P07 (Orange Juice Pack), P08 (Sparkling Water Case).
   - Customer must purchase at least 2 units to receive the 15% discount.

4. **CLEARANCE30 (30% End-of-Season Clearance)**:
   - Eligible Products: P02 (Smart Watch), P04 (Air Fryer), P06 (Coffee Maker).
   - Maximum campaign duration: 14 days.
   - Requires Regional Manager approval before activation.

## Non-Stacking Rule
Promotion codes cannot be combined or stacked on the same receipt. Only one active promo code is allowed per product at a time.
""",

        "discount_approval_rules.md": """# Discount Approval & Margin Protection Rules

## Discount Sign-Off Tiers
Every price discount must follow strict approval thresholds before going live in any store:

- **Tier 1 (0% to 15% discount — PROMO10, BUNDLE15)**:
  - Pre-approved for standard store execution. Store supervisors can activate directly without higher sign-off.
- **Tier 2 (16% to 25% discount — PROMO20)**:
  - Requires written Store Manager approval at least 48 hours before campaign launch.
- **Tier 3 (Above 25% discount — CLEARANCE30 at 30%)**:
  - Any discount strictly greater than 25% requires Regional Manager written sign-off and Finance notification.
  - Only permitted for slow-moving or seasonal inventory aged over 60 days.
  - Discounts above 35% are prohibited company-wide.

## Minimum Gross Margin Rules
Even during promotions, discounted prices must preserve minimum gross margins by category:
- **Electronics (P01, P02, P03)**: Minimum 12% post-discount gross margin.
- **Home Appliances (P04, P05, P06)**: Minimum 15% post-discount gross margin.
- **Beverages (P07, P08)**: Minimum 20% post-discount gross margin. Because beverage margins are tight, Beverages are capped at a maximum 15% discount (PROMO10 or BUNDLE15 only) and may never use PROMO20 or CLEARANCE30.
""",

        "seasonal_planning_guide.md": """# Seasonal Sales & Holiday Planning Guide

## Key Retail Peak Seasons
Store managers should adjust sales forecasts and promotional calendars around three major seasonal peaks:

1. **Ramadan & Eid Peak (Months 3 and 4)**:
   - **Home Appliances** (P04 Air Fryer, P05 Electric Kettle, P06 Coffee Maker) see a 25% demand surge prior to Ramadan.
   - **Beverages** (P07 Orange Juice Pack, P08 Sparkling Water Case) experience high family-pack volume.
   - Recommended promotions: **PROMO10** on Home Appliances and **BUNDLE15** on Beverages.

2. **Summer Heat Peak (Months 6, 7, and 8)**:
   - **Beverages** demand jumps by 30% to 40%, led by S04 (Alexandria) and S01 (Cairo Downtown).
   - Recommended action: Increase safety stock by 35% with supplier **Delta Drinks** and run **BUNDLE15** on P07 and P08.

3. **White Friday & Year-End Holidays (Months 11 and 12)**:
   - Highest revenue months for **Electronics** (P01, P02, P03) and **Home Appliances** (P04, P05, P06), with a 30% lift in unit sales.
   - Recommended promotions: **PROMO20** for flagship items, and **CLEARANCE30** (with Regional Manager sign-off) in late December to clear year-end stock at S03 (Nasr City) and S04 (Alexandria).
""",

        "inventory_restock_guidelines.md": """# Inventory & Supplier Restock Guidelines

## Approved Suppliers and Lead Times
Each product category is sourced exclusively from one primary Egyptian supplier. Planners must account for supplier lead times and minimum order quantities (MOQ):

1. **TechSource EG (Electronics — P01, P02, P03)**:
   - Delivery Lead Time: **7 calendar days**.
   - Minimum Order Quantity (MOQ): **20 units per product**.
   - Required Safety Stock: 10 days of average sales.

2. **Nile Appliances (Home Appliances — P04, P05, P06)**:
   - Delivery Lead Time: **10 calendar days**.
   - Minimum Order Quantity (MOQ): **15 units per product**.
   - Required Safety Stock: 14 days of average sales.

3. **Delta Drinks (Beverages — P07, P08)**:
   - Delivery Lead Time: **3 calendar days**.
   - Minimum Order Quantity (MOQ): **50 units per product**.
   - Required Safety Stock: 5 days of average sales.

## Pre-Promotion Restock Rule
Before launching **PROMO20** or **CLEARANCE30**, stores must verify at least 2.0x normal weekly inventory on hand. Purchase orders must be submitted at least `lead_time + 5` days before the promotion start date (12 days ahead for TechSource EG, 15 days ahead for Nile Appliances).
""",

        "store_targets_2026.md": """# Store Monthly Revenue Targets & Profiles (2026)

## Store Benchmarks
Each store has a monthly revenue target and approved promotional focus for 2026:

- **S01 — Cairo Downtown (Flagship Store)**:
  - Monthly Revenue Target: **450,000 EGP**.
  - Traffic Multiplier: 1.30x baseline. Strongest demand in Electronics (P01, P02, P03) and Home Appliances.
  - Active Store Promotions: PROMO10, PROMO20, BUNDLE15.

- **S02 — Maadi (Residential Premium Store)**:
  - Monthly Revenue Target: **340,000 EGP**.
  - Traffic Multiplier: 1.10x baseline. High basket size in Home Appliances (P04, P06) and Beverages (P07, P08).
  - Active Store Promotions: PROMO10, BUNDLE15.

- **S03 — Nasr City (Family Mall Store)**:
  - Monthly Revenue Target: **390,000 EGP**.
  - Traffic Multiplier: 1.20x baseline. Balanced sales across Electronics, Home Appliances, and Beverages.
  - Active Store Promotions: PROMO10, PROMO20, CLEARANCE30.

- **S04 — Alexandria (Coastal Regional Hub)**:
  - Monthly Revenue Target: **360,000 EGP**.
  - Traffic Multiplier: 1.15x baseline. Major summer spike in Beverages (Months 6–8) and year-end clearance hub.
  - Active Store Promotions: PROMO10, BUNDLE15, CLEARANCE30.

- **S05 — Giza (Neighborhood Value Store)**:
  - Monthly Revenue Target: **300,000 EGP**.
  - Traffic Multiplier: 1.00x baseline. Strong response to 10%–20% discount events on P01, P05, and P07.
  - Active Store Promotions: PROMO10, PROMO20.
""",
    }

    for filename, content in docs.items():
        filepath = os.path.join(DOCS_DIR, filename)
        with open(filepath, mode="w", encoding="utf-8") as f:
            f.write(content.strip() + "\n")
        print(f"Generated policy doc -> {filepath}")


if __name__ == "__main__":
    generate_sales_csv()
    generate_policy_docs()
    print("Done! All Phase 1 datasets and policy documents are ready.")
