"""
data_cleaning.py — Stage 2: Data Cleaning
Handles nulls, duplicates, format issues, and outlier flagging.
"""

import logging
import os
import re
import numpy as np
import pandas as pd

logger = logging.getLogger("cleaning")

PROCESSED_DIR = "data/processed"
os.makedirs(PROCESSED_DIR, exist_ok=True)


# ─── Customers ────────────────────────────────────────────────────────────────

def clean_customers(df: pd.DataFrame) -> pd.DataFrame:
    logger.info("[customers] Starting cleaning — initial rows: %d", len(df))

    # Remove duplicates
    before = len(df)
    df = df.drop_duplicates(subset=["customer_id"])
    logger.info("[customers] Removed %d duplicate rows", before - len(df))

    # Median-impute age
    median_age = df["age"].median()
    null_ages = df["age"].isnull().sum()
    df["age"] = df["age"].fillna(median_age)
    logger.info("[customers] Imputed %d null ages with median %.1f", null_ages, median_age)

    # Validate email format
    email_pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    invalid_mask = ~df["email"].str.match(email_pattern, na=False)
    df.loc[invalid_mask, "email"] = np.nan
    logger.info("[customers] Nullified %d invalid email(s)", invalid_mask.sum())

    # Parse signup_date
    df["signup_date"] = pd.to_datetime(df["signup_date"], errors="coerce")

    # Normalize text
    df["name"]    = df["name"].str.strip().str.title()
    df["city"]    = df["city"].str.strip().str.title()
    df["segment"] = df["segment"].str.strip().str.title()

    logger.info("[customers] Cleaning complete — final rows: %d", len(df))
    return df


# ─── Products ─────────────────────────────────────────────────────────────────

def clean_products(df: pd.DataFrame) -> pd.DataFrame:
    logger.info("[products] Starting cleaning — initial rows: %d", len(df))

    # Fill null brand
    null_brands = df["brand"].isnull().sum()
    df["brand"] = df["brand"].fillna("Unknown")
    logger.info("[products] Filled %d null brands with 'Unknown'", null_brands)

    # Remove invalid prices
    invalid_price = df["sell_price"] <= 0
    logger.info("[products] Removing %d rows with zero/negative sell_price", invalid_price.sum())
    df = df[~invalid_price].copy()

    # Derive profit margin
    df["margin_pct"] = ((df["sell_price"] - df["cost_price"]) / df["sell_price"] * 100).round(2)

    # Normalize text
    df["product_name"] = df["product_name"].str.strip()
    df["category"]     = df["category"].str.strip().str.title()
    df["brand"]        = df["brand"].str.strip().str.title()

    logger.info("[products] Cleaning complete — final rows: %d", len(df))
    return df


# ─── Orders ───────────────────────────────────────────────────────────────────

def _flag_outliers_iqr(series: pd.Series) -> pd.Series:
    """Return boolean Series: True where value is an IQR outlier."""
    q1, q3 = series.quantile(0.25), series.quantile(0.75)
    iqr = q3 - q1
    return (series < q1 - 1.5 * iqr) | (series > q3 + 1.5 * iqr)


def clean_orders(df: pd.DataFrame) -> pd.DataFrame:
    logger.info("[orders] Starting cleaning — initial rows: %d", len(df))

    # Remove full duplicates
    before = len(df)
    df = df.drop_duplicates(subset=["order_id"])
    logger.info("[orders] Removed %d duplicate rows", before - len(df))

    # Clip discounts to [0, 1]
    bad_disc = ((df["discount"] < 0) | (df["discount"] > 1)).sum()
    df["discount"] = df["discount"].clip(0, 1)
    logger.info("[orders] Clipped %d out-of-range discount values", bad_disc)

    # Fill missing shipping_city
    null_cities = df["shipping_city"].isnull().sum()
    df["shipping_city"] = df["shipping_city"].fillna("Unknown")
    logger.info("[orders] Filled %d null shipping_city values", null_cities)

    # Standardize status to Title Case
    df["status"] = df["status"].str.strip().str.title()

    # Parse dates
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")

    # Flag revenue outliers (don't delete)
    df["is_outlier"] = _flag_outliers_iqr(df["revenue"]).astype(int)
    logger.info("[orders] Flagged %d revenue outliers (IQR method)", df["is_outlier"].sum())

    logger.info("[orders] Cleaning complete — final rows: %d", len(df))
    return df


# ─── Entry Point ──────────────────────────────────────────────────────────────

def clean(raw: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Clean all datasets and persist to data/processed/."""
    logger.info("═" * 60)
    logger.info("STAGE 2 — DATA CLEANING")
    logger.info("═" * 60)

    cleaned = {
        "customers": clean_customers(raw["customers"]),
        "products":  clean_products(raw["products"]),
        "orders":    clean_orders(raw["orders"]),
    }

    for key, df in cleaned.items():
        path = os.path.join(PROCESSED_DIR, f"{key}_clean.csv")
        df.to_csv(path, index=False)
        logger.info("Saved cleaned %s → %s", key, path)

    logger.info("Stage 2 complete — all datasets cleaned ✓\n")
    return cleaned


if __name__ == "__main__":
    from data_ingestion import ingest
    raw = ingest()
    cleaned = clean(raw)
    for k, v in cleaned.items():
        print(f"{k}: {v.shape}")
