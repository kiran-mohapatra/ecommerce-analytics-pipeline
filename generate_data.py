"""
generate_data.py — Synthetic E-Commerce Data Generator
Generates customers.csv, products.csv, orders.csv with realistic nulls/duplicates.
"""

import pandas as pd
import numpy as np
import os
import random
from datetime import datetime, timedelta

random.seed(42)
np.random.seed(42)

OUTPUT_DIR = "data/raw"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ─── Customers ────────────────────────────────────────────────────────────────
CITIES = ["Mumbai", "Delhi", "Bengaluru", "Hyderabad", "Chennai",
          "Pune", "Kolkata", "Ahmedabad", "Jaipur", "Lucknow"]
SEGMENTS = ["Consumer", "Corporate", "Home Office"]

def make_customers(n=500):
    ids = [f"CUST{str(i).zfill(4)}" for i in range(1, n+1)]
    names = [f"Customer_{i}" for i in range(1, n+1)]
    emails = [f"user{i}@example.com" for i in range(1, n+1)]
    # inject bad emails
    for idx in random.sample(range(n), 15):
        emails[idx] = "not-an-email"
    ages = np.random.randint(18, 65, size=n).astype(float)
    # inject nulls
    for idx in random.sample(range(n), 30):
        ages[idx] = np.nan
    cities = [random.choice(CITIES) for _ in range(n)]
    segments = [random.choice(SEGMENTS) for _ in range(n)]
    signup_dates = [
        (datetime(2020, 1, 1) + timedelta(days=random.randint(0, 1460))).strftime("%Y-%m-%d")
        for _ in range(n)
    ]
    phones = [f"+91{random.randint(7000000000, 9999999999)}" for _ in range(n)]
    for idx in random.sample(range(n), 50):
        phones[idx] = None

    df = pd.DataFrame({
        "customer_id": ids, "name": names, "email": emails,
        "age": ages, "city": cities, "segment": segments,
        "signup_date": signup_dates, "phone": phones
    })
    # inject duplicates
    dupes = df.sample(10)
    df = pd.concat([df, dupes], ignore_index=True)
    return df

# ─── Products ─────────────────────────────────────────────────────────────────
CATEGORIES = ["Electronics", "Clothing", "Books", "Home & Kitchen",
              "Sports", "Beauty", "Toys", "Automotive"]
BRANDS = ["BrandA", "BrandB", "BrandC", "BrandD", "BrandE", None]

def make_products(n=100):
    ids = [f"PROD{str(i).zfill(3)}" for i in range(1, n+1)]
    names = [f"Product_{i}" for i in range(1, n+1)]
    categories = [random.choice(CATEGORIES) for _ in range(n)]
    sell_prices = np.round(np.random.uniform(50, 5000, n), 2)
    cost_prices = np.round(sell_prices * np.random.uniform(0.4, 0.8, n), 2)
    brands = [random.choice(BRANDS) for _ in range(n)]
    # inject bad prices
    for idx in random.sample(range(n), 5):
        sell_prices[idx] = random.choice([-10, 0])
    stocks = np.random.randint(0, 500, n)

    df = pd.DataFrame({
        "product_id": ids, "product_name": names, "category": categories,
        "sell_price": sell_prices, "cost_price": cost_prices,
        "brand": brands, "stock": stocks
    })
    return df

# ─── Orders ───────────────────────────────────────────────────────────────────
STATUSES = ["Delivered", "Shipped", "Pending", "Cancelled", "returned"]
CHANNELS = ["Web", "Mobile", "In-Store"]
PAYMENT_METHODS = ["Credit Card", "UPI", "Net Banking", "COD", "Wallet"]

def make_orders(n=5000, customer_ids=None, product_ids=None):
    ids = [f"ORD{str(i).zfill(5)}" for i in range(1, n+1)]
    cust_ids = [random.choice(customer_ids) for _ in range(n)]
    prod_ids = [random.choice(product_ids) for _ in range(n)]
    order_dates = [
        (datetime(2022, 1, 1) + timedelta(days=random.randint(0, 730))).strftime("%Y-%m-%d")
        for _ in range(n)
    ]
    quantities = np.random.randint(1, 10, n)
    revenues = np.round(np.random.uniform(100, 10000, n), 2)
    # inject outliers
    for idx in random.sample(range(n), 20):
        revenues[idx] = random.uniform(80000, 150000)
    discounts = np.round(np.random.uniform(0, 0.5, n), 2)
    # inject bad discounts
    for idx in random.sample(range(n), 15):
        discounts[idx] = random.choice([-0.1, 1.5, 2.0])
    statuses = [random.choice(STATUSES) for _ in range(n)]
    channels = [random.choice(CHANNELS) for _ in range(n)]
    payments = [random.choice(PAYMENT_METHODS) for _ in range(n)]
    shipping_cities = [random.choice(CITIES) for _ in range(n)]
    for idx in random.sample(range(n), 100):
        shipping_cities[idx] = None

    df = pd.DataFrame({
        "order_id": ids, "customer_id": cust_ids, "product_id": prod_ids,
        "order_date": order_dates, "quantity": quantities, "revenue": revenues,
        "discount": discounts, "status": statuses, "channel": channels,
        "payment_method": payments, "shipping_city": shipping_cities
    })
    # inject duplicates
    dupes = df.sample(30)
    df = pd.concat([df, dupes], ignore_index=True)
    return df

if __name__ == "__main__":
    customers = make_customers(500)
    products  = make_products(100)
    cust_ids  = [f"CUST{str(i).zfill(4)}" for i in range(1, 501)]
    prod_ids  = [f"PROD{str(i).zfill(3)}" for i in range(1, 101)]
    orders    = make_orders(5000, cust_ids, prod_ids)

    customers.to_csv(f"{OUTPUT_DIR}/customers.csv", index=False)
    products.to_csv(f"{OUTPUT_DIR}/products.csv",   index=False)
    orders.to_csv(f"{OUTPUT_DIR}/orders.csv",        index=False)

    print(f"✅ customers.csv: {len(customers)} rows")
    print(f"✅ products.csv : {len(products)} rows")
    print(f"✅ orders.csv   : {len(orders)} rows")
