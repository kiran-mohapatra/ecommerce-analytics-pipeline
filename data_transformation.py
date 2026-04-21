"""
data_transformation.py — Stage 3: Dimensional Modelling & Aggregations
Builds star schema tables from cleaned data.
"""

import logging
import numpy as np
import pandas as pd

logger = logging.getLogger("transformation")


# ─── Dimension: Customers ─────────────────────────────────────────────────────

def build_dim_customers(customers: pd.DataFrame) -> pd.DataFrame:
    df = customers.copy()

    # Age group buckets
    bins   = [0, 25, 35, 45, 55, 100]
    labels = ["18-25", "26-35", "36-45", "46-55", "55+"]
    df["age_group"] = pd.cut(df["age"], bins=bins, labels=labels, right=True)

    # Tenure in days from signup to today
    today = pd.Timestamp.today()
    df["tenure_days"]         = (today - df["signup_date"]).dt.days.fillna(0).astype(int)
    df["customer_since_year"] = df["signup_date"].dt.year.astype("Int64")

    cols = ["customer_id", "name", "city", "segment",
            "age", "age_group", "tenure_days", "customer_since_year"]
    logger.info("dim_customers built: %d rows", len(df))
    return df[cols].reset_index(drop=True)


# ─── Dimension: Products ──────────────────────────────────────────────────────

def build_dim_products(products: pd.DataFrame) -> pd.DataFrame:
    df = products.copy()

    # Price tier
    def price_tier(price):
        if price < 500:
            return "Budget"
        elif price < 1500:
            return "Mid-Range"
        elif price < 4000:
            return "Premium"
        else:
            return "Luxury"

    df["price_tier"] = df["sell_price"].apply(price_tier)

    cols = ["product_id", "product_name", "category",
            "brand", "sell_price", "cost_price", "margin_pct", "price_tier"]
    logger.info("dim_products built: %d rows", len(df))
    return df[cols].reset_index(drop=True)


# ─── Fact: Orders ─────────────────────────────────────────────────────────────

def build_fact_orders(orders: pd.DataFrame,
                      dim_customers: pd.DataFrame,
                      dim_products: pd.DataFrame) -> pd.DataFrame:
    df = orders.copy()

    # Date parts
    df["order_year"]    = df["order_date"].dt.year.astype("Int64")
    df["order_month"]   = df["order_date"].dt.month.astype("Int64")
    df["order_quarter"] = df["order_date"].dt.quarter.astype("Int64")
    df["order_week"]    = df["order_date"].dt.isocalendar().week.astype("Int64")
    df["order_dow"]     = df["order_date"].dt.day_name()
    df["year_month"]    = df["order_date"].dt.to_period("M").astype(str)

    # Denormalize category and segment
    prod_map = dim_products.set_index("product_id")["category"].to_dict()
    cust_map = dim_customers.set_index("customer_id")["segment"].to_dict()
    df["category"] = df["product_id"].map(prod_map)
    df["segment"]  = df["customer_id"].map(cust_map)

    # Financial metrics
    df["discount_amount"] = (df["revenue"] * df["discount"]).round(2)
    df["net_revenue"]     = (df["revenue"] - df["discount_amount"]).round(2)

    cols = ["order_id", "customer_id", "product_id", "order_date",
            "order_year", "order_month", "order_quarter", "order_week",
            "order_dow", "year_month", "quantity", "revenue",
            "discount", "discount_amount", "net_revenue",
            "status", "channel", "payment_method", "shipping_city",
            "category", "segment", "is_outlier"]
    logger.info("fact_orders built: %d rows", len(df))
    return df[cols].reset_index(drop=True)


# ─── Pre-computed Aggregations ────────────────────────────────────────────────

def build_aggregations(fact: pd.DataFrame) -> dict[str, pd.DataFrame]:
    delivered = fact[fact["status"] == "Delivered"]

    aggs = {}

    # Monthly revenue
    aggs["monthly_revenue"] = (
        delivered.groupby("year_month")
        .agg(orders=("order_id", "count"), revenue=("net_revenue", "sum"))
        .round(2).reset_index()
    )

    # Top customers
    aggs["top_customers"] = (
        delivered.groupby("customer_id")
        .agg(total_spent=("net_revenue", "sum"), orders=("order_id", "count"))
        .round(2).nlargest(10, "total_spent").reset_index()
    )

    # Category revenue
    aggs["category_revenue"] = (
        delivered.groupby("category")
        .agg(revenue=("net_revenue", "sum"), units=("quantity", "sum"))
        .round(2).reset_index()
    )

    # Quarterly revenue
    aggs["quarterly_revenue"] = (
        delivered.groupby(["order_year", "order_quarter"])
        .agg(revenue=("net_revenue", "sum"))
        .round(2).reset_index()
    )

    # Channel split
    aggs["channel_split"] = (
        delivered.groupby("channel")
        .agg(revenue=("net_revenue", "sum"), orders=("order_id", "count"))
        .round(2).reset_index()
    )

    # Segment split
    aggs["segment_split"] = (
        delivered.groupby("segment")
        .agg(revenue=("net_revenue", "sum"), orders=("order_id", "count"))
        .round(2).reset_index()
    )

    logger.info("Pre-computed %d aggregation tables", len(aggs))
    return aggs


# ─── Entry Point ──────────────────────────────────────────────────────────────

def transform(cleaned: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    logger.info("═" * 60)
    logger.info("STAGE 3 — TRANSFORMATION")
    logger.info("═" * 60)

    dim_customers = build_dim_customers(cleaned["customers"])
    dim_products  = build_dim_products(cleaned["products"])
    fact_orders   = build_fact_orders(cleaned["orders"], dim_customers, dim_products)
    aggregations  = build_aggregations(fact_orders)

    result = {
        "dim_customers": dim_customers,
        "dim_products":  dim_products,
        "fact_orders":   fact_orders,
        **aggregations,
    }

    logger.info("Stage 3 complete — star schema ready ✓\n")
    return result


if __name__ == "__main__":
    from data_ingestion import ingest
    from data_cleaning  import clean
    raw     = ingest()
    cleaned = clean(raw)
    tables  = transform(cleaned)
    for k, v in tables.items():
        print(f"{k}: {v.shape}")
