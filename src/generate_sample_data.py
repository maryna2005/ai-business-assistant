"""
Generates realistic, interlinked sample business data for the
AI Business Assistant project: products, customers, sales, and competitors.

Run this file directly (not imported) to (re)create the CSVs in data/sample/.
"""

import random
from datetime import date, timedelta

import numpy as np
import pandas as pd

# A fixed seed means every time you run this script, you get the SAME
# "random" data. This matters for a portfolio project: your screenshots,
# your interview talking points ("revenue dropped 6% in Q2 because...")
# stay consistent every time you regenerate the data.
random.seed(42)
np.random.seed(42)

OUTPUT_FOLDER = "data/sample"

REGIONS = ["North America", "Europe", "Asia Pacific"]
COUNTRIES_BY_REGION = {
    "North America": ["United States", "Canada"],
    "Europe": ["Germany", "Netherlands", "United Kingdom", "France"],
    "Asia Pacific": ["Japan", "Singapore", "Australia"],
}

CATEGORIES = {
    "Lighting": {"cost_range": (8, 40), "margin": 2.3},
    "Kitchen Appliances": {"cost_range": (25, 120), "margin": 2.0},
    "Personal Care": {"cost_range": (10, 60), "margin": 2.5},
    "Home Comfort": {"cost_range": (30, 150), "margin": 1.9},
}

PRODUCT_ADJECTIVES = ["Smart", "Compact", "Pro", "Essential", "Eco", "Ultra", "Classic"]
PRODUCT_NOUNS = {
    "Lighting": ["LED Bulb", "Desk Lamp", "Ceiling Light", "Smart Strip", "Floor Lamp"],
    "Kitchen Appliances": ["Kettle", "Blender", "Toaster", "Coffee Maker", "Air Fryer"],
    "Personal Care": ["Hair Dryer", "Trimmer", "Electric Toothbrush", "Shaver"],
    "Home Comfort": ["Air Purifier", "Fan", "Space Heater", "Humidifier"],
}


def generate_products(n_products: int = 40) -> pd.DataFrame:
    """Creates the master product list. Each product belongs to one category
    and gets a cost, a price (cost x margin, rounded), a launch date, a
    warranty length, and a primary region."""
    rows = []
    for i in range(1, n_products + 1):
        category = random.choice(list(CATEGORIES.keys()))
        cost_min, cost_max = CATEGORIES[category]["cost_range"]
        unit_cost = round(random.uniform(cost_min, cost_max), 2)
        margin_factor = CATEGORIES[category]["margin"] + random.uniform(-0.2, 0.2)
        unit_price = round(unit_cost * margin_factor, 2)

        adjective = random.choice(PRODUCT_ADJECTIVES)
        noun = random.choice(PRODUCT_NOUNS[category])
        product_name = f"{adjective} {noun}"

        # Products launched between 3 years ago and 30 days ago
        days_ago = random.randint(30, 3 * 365)
        launch_date = date.today() - timedelta(days=days_ago)

        rows.append({
            "product_id": f"PRD-{i:04d}",
            "product_name": product_name,
            "category": category,
            "unit_price": unit_price,
            "unit_cost": unit_cost,
            "launch_date": launch_date.isoformat(),
            "warranty_years": random.choice([1, 1, 2, 2, 3]),
            "region": random.choice(REGIONS),
        })
    return pd.DataFrame(rows)


def generate_customers(n_customers: int = 150) -> pd.DataFrame:
    """Creates the master customer list, each assigned a segment and a
    country (which determines their region for later analysis)."""
    segments = ["Enterprise", "SMB", "Consumer"]
    rows = []
    for i in range(1, n_customers + 1):
        region = random.choice(REGIONS)
        country = random.choice(COUNTRIES_BY_REGION[region])
        days_ago = random.randint(0, 3 * 365)
        join_date = date.today() - timedelta(days=days_ago)

        rows.append({
            "customer_id": f"CUST-{i:04d}",
            "customer_name": f"Customer {i:04d}",
            "customer_segment": random.choices(segments, weights=[15, 35, 50])[0],
            "country": country,
            "join_date": join_date.isoformat(),
        })
    return pd.DataFrame(rows)


def generate_sales(products: pd.DataFrame, customers: pd.DataFrame, n_sales: int = 4000) -> pd.DataFrame:
    """Creates the transaction log. Each row is one sale, linking a product
    to a customer, with a date, quantity, discount, and region.

    Includes a simple seasonality effect (more sales in Nov/Dec) so later
    charts show realistic trends instead of flat noise."""
    rows = []
    start_date = date.today() - timedelta(days=2 * 365)

    product_ids = products["product_id"].tolist()
    customer_ids = customers["customer_id"].tolist()

    for i in range(1, n_sales + 1):
        random_days = random.randint(0, 2 * 365)
        sale_date = start_date + timedelta(days=random_days)

        # Seasonality boost: November and December get more sales
        seasonal_weight = 1.8 if sale_date.month in (11, 12) else 1.0
        units_sold = max(1, int(np.random.poisson(3) * seasonal_weight))

        rows.append({
            "sale_id": f"SALE-{i:05d}",
            "date": sale_date.isoformat(),
            "product_id": random.choice(product_ids),
            "customer_id": random.choice(customer_ids),
            "units_sold": units_sold,
            "discount_percent": random.choices([0, 5, 10, 15, 20], weights=[50, 20, 15, 10, 5])[0],
            "region": random.choice(REGIONS),
        })
    return pd.DataFrame(rows)


def generate_competitors(products: pd.DataFrame, n_per_category: int = 3) -> pd.DataFrame:
    """Creates competitor products matched by category, with a price
    somewhat close to (but not identical to) our own products, so later
    price-comparison charts look realistic."""
    rows = []
    competitor_names = ["NovaTech", "Brightline", "HomeCore", "Vivelux", "Primeon"]
    counter = 1
    for category, info in CATEGORIES.items():
        cost_min, cost_max = info["cost_range"]
        for _ in range(n_per_category):
            unit_cost = random.uniform(cost_min, cost_max)
            price = round(unit_cost * random.uniform(1.7, 2.6), 2)
            rows.append({
                "competitor_id": f"COMP-{counter:04d}",
                "competitor_name": random.choice(competitor_names),
                "competitor_product": f"{random.choice(PRODUCT_ADJECTIVES)} {random.choice(PRODUCT_NOUNS[category])}",
                "category": category,
                "price": price,
                "warranty_years": random.choice([1, 2, 3]),
                "quality_rating": round(random.uniform(2.5, 5.0), 1),
            })
            counter += 1
    return pd.DataFrame(rows)


def main():
    import os
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    products = generate_products()
    customers = generate_customers()
    sales = generate_sales(products, customers)
    competitors = generate_competitors(products)

    products.to_csv(f"{OUTPUT_FOLDER}/products.csv", index=False)
    customers.to_csv(f"{OUTPUT_FOLDER}/customers.csv", index=False)
    sales.to_csv(f"{OUTPUT_FOLDER}/sales.csv", index=False)
    competitors.to_csv(f"{OUTPUT_FOLDER}/competitors.csv", index=False)

    print(f"Generated {len(products)} products -> {OUTPUT_FOLDER}/products.csv")
    print(f"Generated {len(customers)} customers -> {OUTPUT_FOLDER}/customers.csv")
    print(f"Generated {len(sales)} sales -> {OUTPUT_FOLDER}/sales.csv")
    print(f"Generated {len(competitors)} competitor entries -> {OUTPUT_FOLDER}/competitors.csv")


if __name__ == "__main__":
    main()