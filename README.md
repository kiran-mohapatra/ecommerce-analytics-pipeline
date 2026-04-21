# E-Commerce Data Analytics Pipeline

A complete, production-style ETL pipeline with interactive Streamlit dashboard.

## Project Structure

```
ecommerce_pipeline/
├── generate_data.py         # Synthetic data generator (500 customers, 100 products, 5000 orders)
├── data_ingestion.py        # Stage 1: Load & validate raw CSVs
├── data_cleaning.py         # Stage 2: Null handling, dedup, outlier flagging
├── data_transformation.py  # Stage 3: Star schema + aggregations
├── data_loading.py          # Stage 4: SQLite warehouse + 10 SQL reports
├── main.py                  # Orchestrator with scheduler
├── requirements.txt
├── dashboard/
│   └── app.py              # Streamlit 6-tab dashboard
└── data/
    ├── raw/                 # Raw CSVs (generated)
    ├── processed/           # Cleaned CSVs (audit trail)
    ├── reports/             # SQL report CSVs
    └── ecommerce_warehouse.db
```

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Generate synthetic data
```bash
python generate_data.py
```

### 3. Run the full pipeline (once)
```bash
python main.py
```

### 4. Schedule daily runs at 2 AM
```bash
python main.py --schedule daily --time 02:00
```

### 5. Launch the dashboard
```bash
streamlit run dashboard/app.py
```

## Pipeline Stages

| Stage | File | What it does |
|-------|------|--------------|
| 1 | `data_ingestion.py` | Loads CSVs, validates schema, logs quality |
| 2 | `data_cleaning.py` | Removes dupes, imputes nulls, flags outliers |
| 3 | `data_transformation.py` | Builds star schema, derives features |
| 4 | `data_loading.py` | Loads SQLite DB, runs 10 SQL reports |

## Dashboard Tabs

1. **KPI Overview** — 6 metric cards + status breakdown
2. **Revenue Trends** — Monthly area chart, quarterly bars, day-of-week heatmap
3. **Top Performers** — Top 10 products and customers
4. **Category Analysis** — Revenue donut, grouped bars, price-tier treemap
5. **Customer Insights** — Segment, age group, city breakdown
6. **Order Intelligence** — Status/payment/channel donuts + raw data explorer + custom SQL

## Tech Stack

- **Python 3.10+** — Pipeline logic
- **Pandas / NumPy** — Data manipulation
- **SQLite** — Embedded warehouse (no setup needed)
- **Streamlit** — Interactive dashboard
- **Plotly** — Charts
- **schedule** — Lightweight job scheduler
