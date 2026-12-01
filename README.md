# flip.kz Books Pipeline (Playwright → pandas → SQLite → Airflow)

Mini data pipeline "from website to database" for the Data Collection & Preparation course.

## Website
[flip.kz](https://www.flip.kz/catalog?subsection=1) – online bookstore (Kazakhstan), "Books" catalog (~60 items per page, paginated via `&page=N`).
Scraped fields: title, price, old price, discount, rating, number of reviews, binding, year, publisher, series, flags (new / ad / installment), availability, URL.

## Pipeline
| Step | File | Result |
|---|---|---|
| Scrape (Playwright, Chromium) | `src/scraper.py` | `data/raw.json` (360 raw records, 6 pages) |
| Clean (pandas) | `src/cleaner.py` | `data/clean.csv` (dedup by product ID, price/text normalization, type conversion, missing values) |
| Load (sqlite3, upsert) | `src/loader.py` + `schema.sql` | `data/output.db`, table `books` |
| Orchestrate | `airflow_dag.py` | DAG `flipkz_books_pipeline`: scrape → clean → load → verify, `@daily`, 2 retries |

## Setup
Python 3.11.
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

## Run scraping (step by step, without Airflow)
```bash
python -m src.scraper --pages 6
python -m src.cleaner
python -m src.loader
sqlite3 data/output.db "SELECT COUNT(*) FROM books;"
```
Expected: `saved 360 raw records`, `clean records: 360`, `table 'books' now has 360 rows`.

## Run Airflow
```bash
source airflow_env.sh            # AIRFLOW_HOME=./airflow_home, DAGs folder = repo root
airflow db migrate
airflow users create --username admin --password admin --firstname a --lastname a --role Admin --email a@a.com
airflow scheduler                # terminal 1
airflow webserver -d --port 8080 # terminal 2, UI: http://localhost:8080
```
Enable the DAG `flipkz_books_pipeline` and press **Trigger DAG**. Quick check without scheduler: `airflow dags test flipkz_books_pipeline 2026-12-01`.

Expected: all 4 tasks green; `verify` log ends with `VERIFY OK: pipeline finished, 360 >= 200`. Task logs: `airflow_home/logs/`.

## Troubleshooting (macOS)
Airflow workers/webserver may crash with `SIGSEGV` because of the `setproctitle` package (crash after `fork`). Fix inside the venv:
```bash
pip uninstall -y setproctitle
python - <<'EOF'
import sysconfig, pathlib
p = pathlib.Path(sysconfig.get_paths()["purelib"]) / "setproctitle.py"
p.write_text('def setproctitle(title): pass\ndef getproctitle(): return ""\ndef setthreadtitle(title): pass\ndef getthreadtitle(): return ""\n')
EOF
```
`airflow_env.sh` also sets `OBJC_DISABLE_INITIALIZE_FORK_SAFETY=YES` and `no_proxy=*`.

## Database schema
See `schema.sql` (table `books`, primary key `product_id`).