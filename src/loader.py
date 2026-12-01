"""Load data/clean.csv into SQLite (data/output.db). Idempotent: upsert by product_id."""
import logging
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN_PATH = ROOT / "data" / "clean.csv"
DB_PATH = ROOT / "data" / "output.db"
SCHEMA_PATH = ROOT / "schema.sql"

log = logging.getLogger("loader")

COLUMNS = ["product_id", "title", "price_kzt", "old_price_kzt", "discount_pct", "rating",
           "reviews_count", "binding", "year", "publisher", "series", "is_new", "is_ad",
           "installment", "available", "page", "url", "scraped_at"]

UPSERT = f"""
INSERT INTO books ({", ".join(COLUMNS)})
VALUES ({", ".join("?" for _ in COLUMNS)})
ON CONFLICT(product_id) DO UPDATE SET
    {", ".join(f"{c}=excluded.{c}" for c in COLUMNS if c != "product_id")},
    loaded_at=strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
"""


def to_python(v):
    """NaN/NA -> None, numpy/pandas scalars -> native Python."""
    if pd.isna(v):
        return None
    if hasattr(v, "item"):
        v = v.item()
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return v


def load(clean_path: Path = CLEAN_PATH, db_path: Path = DB_PATH) -> int:
    df = pd.read_csv(clean_path)
    rows = [tuple(to_python(v) for v in rec) for rec in df[COLUMNS].itertuples(index=False, name=None)]
    log.info("read %s rows from %s", len(rows), clean_path)

    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.executescript(Path(SCHEMA_PATH).read_text(encoding="utf-8"))
        conn.executemany(UPSERT, rows)
        total = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    log.info("upserted %s rows; table 'books' now has %s rows (%s)", len(rows), total, db_path)
    return total


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    load()