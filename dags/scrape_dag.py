"""
scrape_dag.py
-------------
Airflow DAG jo humari pipeline ko do tasks mein chalata hai:

    scrape_and_stage  ->  Selenium se scrape karo, data/raw/ mein save karo,
                          staging_products table mein bhi daal do
    clean_and_load    ->  raw file uthao, clean karo, data/cleaned/ mein
                          save karo, clean_products table mein daal do

Dono tasks alag isliye hain: agar cleaning step fail ho, scraping dobara
nahi karni padti — Airflow retry sirf clean_and_load ko retry karega.

SETUP (WSL2 mein, jaha tumne Airflow already chalaya hai):
    Is file ko apne AIRFLOW_HOME/dags/ folder mein copy karo, ya symlink
    bana do:
        ln -s /path/to/DataEng-Task/dags/scrape_dag.py $AIRFLOW_HOME/dags/

    Airflow ko DataEng-Task/scraper package import karne ke liye project
    root path mein add karna padta hai — neeche sys.path.append() isi
    liye hai.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

# DataEng-Task ka root folder (dags/ se ek level upar) path mein add karo
# taake `from scraper import ...` kaam kare.
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.append(project_root)

from scraper import cleaner, database, scraper  # noqa: E402  (import after sys.path fix)

default_args = {
    "owner": "hayat",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}


def scrape_and_stage(**context) -> None:
    """Task 1: website scrape karo, raw file + staging table mein save karo."""
    products = scraper.fetch_raw_products()
    raw_file_path = scraper.dump_to_raw(products)

    database.init_db()
    database.insert_staging(products)

    # Agla task ye file path XCom se utha lega
    context["ti"].xcom_push(key="raw_file_path", value=raw_file_path)


def clean_and_load(**context) -> None:
    """Task 2: raw file uthao, clean karo, cleaned file + final table mein save karo."""
    raw_file_path = context["ti"].xcom_pull(
        task_ids="scrape_and_stage", key="raw_file_path"
    )

    with open(raw_file_path, "r", encoding="utf-8") as f:
        raw_products = json.load(f)

    cleaned_products = cleaner.clean_batch(raw_products)
    cleaner.dump_to_cleaned(cleaned_products)
    database.insert_clean(cleaned_products)


with DAG(
    dag_id="lush_toners_scrape_dag",
    description="Lush toners page scrape -> stage -> clean -> MySQL load",
    default_args=default_args,
    schedule="@daily",
    start_date=datetime(2026, 7, 1),
    catchup=False,
    tags=["scraping", "lush", "dataeng-task"],
) as dag:

    scrape_task = PythonOperator(
        task_id="scrape_and_stage",
        python_callable=scrape_and_stage,
    )

    clean_task = PythonOperator(
        task_id="clean_and_load",
        python_callable=clean_and_load,
    )

    scrape_task >> clean_task
