"""
data_ingestion.py — Stage 1: Data Ingestion & Validation Gate
Loads raw CSVs, validates schema, logs quality metrics.
"""

import logging
import os
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.FileHandler("pipeline.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("ingestion")

RAW_DIR = "data/raw"

REQUIRED_COLUMNS = {
    "customers": ["customer_id", "name", "email", "age", "city", "segment", "signup_date"],
    "products":  ["product_id", "product_name", "category", "sell_price", "cost_price"],
    "orders":    ["order_id", "customer_id", "product_id", "order_date",
                  "quantity", "revenue", "discount", "status"],
}


def load_csv(filename: str) -> pd.DataFrame:
    """Load a CSV from the raw data directory."""
    path = os.path.join(RAW_DIR, filename)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Required file not found: {path}")
    df = pd.read_csv(path)
    logger.info(f"Loaded '{filename}': {df.shape[0]} rows × {df.shape[1]} cols")
    return df


def validate_columns(df: pd.DataFrame, name: str, required: list[str]) -> None:
    """Halt pipeline if any required column is missing."""
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"[{name}] Missing required columns: {missing}")
    logger.info(f"[{name}] Schema validation passed ✓")


def log_quality(df: pd.DataFrame, name: str) -> None:
    """Log null counts per column."""
    nulls = df.isnull().sum()
    null_report = nulls[nulls > 0].to_dict()
    logger.info(f"[{name}] Null summary: {null_report}")
    dup_count = df.duplicated().sum()
    logger.info(f"[{name}] Duplicate rows: {dup_count}")


def ingest() -> dict[str, pd.DataFrame]:
    """
    Entry point. Returns validated raw DataFrames.
    Raises on missing files or schema violations.
    """
    logger.info("═" * 60)
    logger.info("STAGE 1 — DATA INGESTION")
    logger.info("═" * 60)

    files = {
        "customers": "customers.csv",
        "products":  "products.csv",
        "orders":    "orders.csv",
    }

    data = {}
    for key, fname in files.items():
        df = load_csv(fname)
        validate_columns(df, key, REQUIRED_COLUMNS[key])
        log_quality(df, key)
        data[key] = df

    logger.info("Stage 1 complete — all files ingested ✓\n")
    return data


if __name__ == "__main__":
    data = ingest()
    for k, v in data.items():
        print(f"{k}: {v.shape}")
