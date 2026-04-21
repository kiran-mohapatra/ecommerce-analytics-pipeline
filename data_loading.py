"""
data_loading.py — Stage 4: Load into SQLite Warehouse & Generate SQL Reports
"""

import logging
import os
import sqlite3
import pandas as pd

logger = logging.getLogger("loading")

DB_PATH     = "data/ecommerce_warehouse.db"
REPORTS_DIR = "data/reports"
os.makedirs(REPORTS_DIR, exist_ok=True)


# ─── DDL ──────────────────────────────────────────────────────────────────────

DDL = """
CREATE TABLE IF NOT EXISTS dim_customers (
    customer_id          TEXT PRIMARY KEY,
    name                 TEXT,
    city                 TEXT,
    segment              TEXT,
    age                  REAL,
    age_group            TEXT,
    tenure_days          INTEGER,
    customer_since_year  INTEGER
);

CREATE TABLE IF NOT EXISTS dim_products (
    product_id    TEXT PRIMARY KEY,
    product_name  TEXT,
    category      TEXT,
    brand         TEXT,
    sell_price    REAL,
    cost_price    REAL,
    margin_pct    REAL,
    price_tier    TEXT
);

CREATE TABLE IF NOT EXISTS fact_orders (
    order_id         TEXT PRIMARY KEY,
    customer_id      TEXT REFERENCES dim_customers(customer_id),
    product_id       TEXT REFERENCES dim_products(product_id),
    order_date       TEXT,
    order_year       INTEGER,
    order_month      INTEGER,
    order_quarter    INTEGER,
    order_week       INTEGER,
    order_dow        TEXT,
    year_month       TEXT,
    quantity         INTEGER,
    revenue          REAL,
    discount         REAL,
    discount_amount  REAL,
    net_revenue      REAL,
    status           TEXT,
    channel          TEXT,
    payment_method   TEXT,
    shipping_city    TEXT,
    category         TEXT,
    segment          TEXT,
    is_outlier       INTEGER
);
"""

# ─── 10 Analytical SQL Queries ────────────────────────────────────────────────

QUERIES = {
    "01_kpi_summary": """
        SELECT
            COUNT(DISTINCT order_id)  AS total_orders,
            COUNT(DISTINCT customer_id) AS total_customers,
            ROUND(SUM(net_revenue), 2)  AS total_revenue,
            ROUND(AVG(net_revenue), 2)  AS avg_order_value,
            SUM(quantity)               AS units_sold,
            ROUND(AVG(discount)*100, 2) AS avg_discount_pct
        FROM fact_orders
        WHERE status = 'Delivered';
    """,

    "02_monthly_revenue": """
        SELECT year_month,
               COUNT(order_id)           AS orders,
               ROUND(SUM(net_revenue),2) AS revenue
        FROM fact_orders
        WHERE status = 'Delivered'
        GROUP BY year_month
        ORDER BY year_month;
    """,

    "03_top10_customers": """
        SELECT dc.name, dc.city, dc.segment,
               COUNT(fo.order_id)           AS orders,
               ROUND(SUM(fo.net_revenue),2) AS total_spent
        FROM fact_orders fo
        JOIN dim_customers dc ON fo.customer_id = dc.customer_id
        WHERE fo.status = 'Delivered'
        GROUP BY fo.customer_id
        ORDER BY total_spent DESC
        LIMIT 10;
    """,

    "04_top10_products": """
        SELECT dp.product_name, dp.category, dp.price_tier,
               SUM(fo.quantity)             AS units_sold,
               ROUND(SUM(fo.net_revenue),2) AS revenue
        FROM fact_orders fo
        JOIN dim_products dp ON fo.product_id = dp.product_id
        WHERE fo.status = 'Delivered'
        GROUP BY fo.product_id
        ORDER BY revenue DESC
        LIMIT 10;
    """,

    "05_category_analysis": """
        SELECT category,
               COUNT(order_id)              AS orders,
               SUM(quantity)                AS units_sold,
               ROUND(SUM(net_revenue),2)    AS revenue,
               ROUND(AVG(discount)*100, 2)  AS avg_discount_pct
        FROM fact_orders
        WHERE status = 'Delivered'
        GROUP BY category
        ORDER BY revenue DESC;
    """,

    "06_quarterly_growth": """
        SELECT order_year, order_quarter,
               ROUND(SUM(net_revenue),2) AS quarterly_revenue
        FROM fact_orders
        WHERE status = 'Delivered'
        GROUP BY order_year, order_quarter
        ORDER BY order_year, order_quarter;
    """,

    "07_channel_performance": """
        SELECT channel,
               COUNT(order_id)              AS orders,
               ROUND(SUM(net_revenue),2)    AS revenue,
               ROUND(AVG(net_revenue),2)    AS avg_order_value
        FROM fact_orders
        WHERE status = 'Delivered'
        GROUP BY channel
        ORDER BY revenue DESC;
    """,

    "08_order_status_split": """
        SELECT status,
               COUNT(order_id)           AS orders,
               ROUND(SUM(revenue),2)     AS gross_revenue
        FROM fact_orders
        GROUP BY status
        ORDER BY orders DESC;
    """,

    "09_segment_revenue": """
        SELECT segment,
               COUNT(DISTINCT customer_id)  AS customers,
               COUNT(order_id)              AS orders,
               ROUND(SUM(net_revenue),2)    AS revenue
        FROM fact_orders
        WHERE status = 'Delivered'
        GROUP BY segment
        ORDER BY revenue DESC;
    """,

    "10_day_of_week": """
        SELECT order_dow,
               COUNT(order_id)              AS orders,
               ROUND(AVG(net_revenue),2)    AS avg_revenue
        FROM fact_orders
        WHERE status = 'Delivered'
        GROUP BY order_dow
        ORDER BY orders DESC;
    """,
}


# ─── Loader ───────────────────────────────────────────────────────────────────

def load(tables: dict[str, pd.DataFrame]) -> None:
    logger.info("═" * 60)
    logger.info("STAGE 4 — LOADING")
    logger.info("═" * 60)

    conn = sqlite3.connect(DB_PATH)

    # Apply DDL
    conn.executescript(DDL)
    conn.commit()
    logger.info("DDL applied — tables created (if not exist)")

    # Load star-schema tables (idempotent)
    for tbl in ["dim_customers", "dim_products", "fact_orders"]:
        df = tables[tbl]
        df.to_sql(tbl, conn, if_exists="replace", index=False)
        logger.info("Loaded '%s': %d rows → %s", tbl, len(df), DB_PATH)

    # Run analytical queries and save reports
    logger.info("Running %d SQL report queries…", len(QUERIES))
    for name, sql in QUERIES.items():
        try:
            result = pd.read_sql_query(sql, conn)
            out_path = os.path.join(REPORTS_DIR, f"{name}.csv")
            result.to_csv(out_path, index=False)
            logger.info("  ✓ %s — %d rows → %s", name, len(result), out_path)
        except Exception as exc:
            logger.error("  ✗ %s failed: %s", name, exc)

    conn.close()
    logger.info("Stage 4 complete — warehouse loaded, reports saved ✓\n")


if __name__ == "__main__":
    from data_ingestion     import ingest
    from data_cleaning      import clean
    from data_transformation import transform
    raw     = ingest()
    cleaned = clean(raw)
    tables  = transform(cleaned)
    load(tables)
    print(f"Warehouse: {DB_PATH}")
