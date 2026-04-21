"""
main.py — Pipeline Orchestrator
Runs all four stages end-to-end. Optionally schedules recurring runs.
"""

import argparse
import logging
import time
import schedule

from data_ingestion      import ingest
from data_cleaning       import clean
from data_transformation import transform
from data_loading        import load

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.FileHandler("pipeline.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("main")


def run_pipeline() -> None:
    """Execute the full ETL pipeline."""
    logger.info("▶ PIPELINE START")
    try:
        raw     = ingest()
        cleaned = clean(raw)
        tables  = transform(cleaned)
        load(tables)
        logger.info("✅ PIPELINE COMPLETE\n")
    except Exception as exc:
        logger.error("❌ PIPELINE FAILED: %s", exc, exc_info=True)
        raise


def main():
    parser = argparse.ArgumentParser(description="E-Commerce Data Pipeline")
    parser.add_argument("--schedule", choices=["once", "daily", "hourly"],
                        default="once", help="Run mode (default: once)")
    parser.add_argument("--time", default="02:00",
                        help="Time for daily run (HH:MM, default: 02:00)")
    args = parser.parse_args()

    if args.schedule == "once":
        run_pipeline()

    elif args.schedule == "daily":
        logger.info("Scheduler: daily run at %s", args.time)
        schedule.every().day.at(args.time).do(run_pipeline)
        run_pipeline()  # run immediately on start
        while True:
            schedule.run_pending()
            time.sleep(60)

    elif args.schedule == "hourly":
        logger.info("Scheduler: hourly run")
        schedule.every().hour.do(run_pipeline)
        run_pipeline()
        while True:
            schedule.run_pending()
            time.sleep(60)


if __name__ == "__main__":
    main()
