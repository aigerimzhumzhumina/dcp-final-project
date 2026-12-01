"""Airflow DAG: flip.kz books -> scrape -> clean -> load -> verify (SQLite)."""
import logging
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

ROOT = Path(__file__).resolve().parent
PY = sys.executable  
DB_PATH = ROOT / "data" / "output.db"
MIN_RECORDS = 200

log = logging.getLogger("airflow.task")

default_args = {
    "owner": "dcp-team",
    "retries": 2,                         
    "retry_delay": timedelta(minutes=2),
    "execution_timeout": timedelta(minutes=15),
}


def verify_db():
    with sqlite3.connect(DB_PATH) as conn:
        total = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
        with_rating = conn.execute("SELECT COUNT(rating) FROM books").fetchone()[0]
        last = conn.execute("SELECT MAX(loaded_at) FROM books").fetchone()[0]
    log.info("VERIFY: table books has %s rows (%s with rating), last load: %s", total, with_rating, last)
    if total < MIN_RECORDS:
        raise ValueError(f"Expected >= {MIN_RECORDS} rows, got {total}")
    log.info("VERIFY OK: pipeline finished, %s >= %s", total, MIN_RECORDS)


with DAG(
    dag_id="flipkz_books_pipeline",
    description="Scrape flip.kz books (Playwright) -> clean (pandas) -> load into SQLite",
    default_args=default_args,
    start_date=datetime(2026, 12, 1),
    schedule="@daily",                     
    catchup=False,
    max_active_runs=1,
    tags=["dcp", "final-project"],
) as dag:

    scrape = BashOperator(
        task_id="scrape",
        bash_command=f'cd "{ROOT}" && "{PY}" -m src.scraper --pages 6',
    )

    clean = BashOperator(
        task_id="clean",
        bash_command=f'cd "{ROOT}" && "{PY}" -m src.cleaner',
    )

    load = BashOperator(
        task_id="load",
        bash_command=f'cd "{ROOT}" && "{PY}" -m src.loader',
    )

    verify = PythonOperator(task_id="verify", python_callable=verify_db)

    scrape >> clean >> load >> verify