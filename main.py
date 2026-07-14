"""
main.py
-------
Poori pipeline ka entry point jab Airflow ke bina, seedha manually run
karna ho: `python main.py`

Airflow DAG (dags/scrape_dag.py) isi logic ko do alag tasks mein todta
hai — lekin core code scraper/ package mein shared hai, isliye dono
jagah same functions use hote hain.
"""

from scraper import cleaner, database, scraper
from scraper.logger import get_logger

logger = get_logger(__name__)


def run_pipeline() -> None:
    logger.info("=== Lush Toners Pipeline Shuru ===")

    database.init_db()

    logger.info("[Step 1/3] Scraping...")
    raw_products = scraper.fetch_raw_products()
    scraper.dump_to_raw(raw_products)
    database.insert_staging(raw_products)

    logger.info("[Step 2/3] Cleaning...")
    cleaned_products = cleaner.clean_batch(raw_products)
    cleaner.dump_to_cleaned(cleaned_products)
    logger.info("%d unique clean records banaye.", len(cleaned_products))

    logger.info("[Step 3/3] Loading into final table...")
    database.insert_clean(cleaned_products)

    logger.info("=== Pipeline Complete ===")


if __name__ == "__main__":
    run_pipeline()
