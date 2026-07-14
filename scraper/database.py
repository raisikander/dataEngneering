"""
database.py
-----------
SQLite ke saath saara kaam yahan hota hai. Do tables:

    staging_products  -> raw scraped values, bilkul as-is (audit trail ke liye)
    clean_products    -> final, saaf data jo actually use hoga

Dono tables rakhne ka fayda: agar cleaning logic mein bug nikle, tumhare
paas raw data hai reprocess karne ke liye — scrape dobara nahi karni padegi.

SQLite mein XAMPP/server start karne ki zaroorat nahi — database ek
simple file hoti hai (data/lush_toners.db), jo khud-ba-khud ban jaati hai.
"""

import sqlite3
from contextlib import contextmanager

from . import config
from .logger import get_logger

logger = get_logger(__name__)

schema_statements = [
    """
    CREATE TABLE IF NOT EXISTS staging_products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        raw_name TEXT,
        raw_price TEXT,
        raw_availability TEXT,
        scraped_at TEXT,
        loaded_at TEXT DEFAULT (datetime('now'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS clean_products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        price REAL,
        availability TEXT CHECK (
            availability IN ('in_stock', 'low_stock', 'out_of_stock', 'unknown')
        ),
        scraped_at TEXT,
        loaded_at TEXT DEFAULT (datetime('now')),
        UNIQUE(name, scraped_at)
    )
    """,
]


@contextmanager
def get_connection():
    """Connection open/close ka boilerplate ek jagah."""
    connection = sqlite3.connect(config.db_path)
    connection.execute("PRAGMA foreign_keys = ON;")
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def init_db() -> None:
    """Database file aur tables banata hai agar already nahi bane."""
    with get_connection() as connection:
        cursor = connection.cursor()
        for statement in schema_statements:
            cursor.execute(statement)
        cursor.close()
    logger.info("Database ready: %s", config.db_path)


def insert_staging(raw_products: list[dict]) -> None:
    with get_connection() as connection:
        connection.executemany(
            """
            INSERT INTO staging_products
                (raw_name, raw_price, raw_availability, scraped_at)
            VALUES (:raw_name, :raw_price, :raw_availability, :scraped_at)
            """,
            raw_products,
        )
    logger.info("%d raw records staging_products mein gaye.", len(raw_products))


def insert_clean(cleaned_products: list[dict]) -> None:
    with get_connection() as connection:
        connection.executemany(
            """
            INSERT OR IGNORE INTO clean_products
                (name, price, availability, scraped_at)
            VALUES (:name, :price, :availability, :scraped_at)
            """,
            cleaned_products,
        )
    logger.info("%d clean records clean_products mein gaye.", len(cleaned_products))


if __name__ == "__main__":
    init_db()
