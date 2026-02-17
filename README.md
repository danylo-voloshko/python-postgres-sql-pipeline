# Mini SQL Pipeline (Python + PostgreSQL)

Portfolio mini-project to demonstrate SQL fundamentals and a simple ETL pipeline.

## What it does
- Generates demo dataset `data/trades.csv` (500 rows) with a small percentage of invalid records
- Loads data into PostgreSQL:
  - `raw_trades` — staging table (as-is CSV, text fields)
  - `clean_trades` — typed & validated table with calculated fields
  - `symbols` — dictionary table (for JOIN + normalization)
- Data cleaning in `load_pg.py`:
  - deduplicate by `trade_id` (keep latest by `close_time`)
  - validate (`side`, numeric fields, timestamps, duration >= 0)
  - calculate:
    - `pnl_usdt`
    - `duration_sec`
- SQL showcase queries: JOIN, GROUP BY/HAVING, window functions, index + EXPLAIN

## Tech stack
- Python 3.12
- PostgreSQL 18
- psycopg2-binary, python-dotenv
- pgAdmin 4

## Project structure
- `data/trades.csv` — generated dataset
- `src/generate_trades_csv.py` — dataset generator
- `src/load_pg.py` — ETL loader (raw → clean + quality stats)
- `sql/schema.sql` — database schema (tables + index)
- `sql/queries.sql` — SQL showcase queries

## Setup & Run
### 1) Create DB
Create database `mini_sql_pipeline` in pgAdmin.

### 2) Create tables (run in pgAdmin Query Tool)
Run `sql/schema.sql` in pgAdmin Query Tool to create `symbols`, `raw_trades`, `clean_trades`.


### 3) Install dependencies
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
pip install psycopg2-binary python-dotenv
```
### 4) Create `.env`

```env
PGHOST=localhost
PGPORT=5432
PGDATABASE=mini_sql_pipeline
PGUSER=postgres
PGPASSWORD=YOUR_PASSWORD
```
### 5) Generate CSV
```bash
python src/generate_trades_csv.py
```

### 6) Load into PostgreSQL
```bash
python src/load_pg.py
```
Example loader output:

- Raw rows: 500
- Duplicate trade_id (count): 1
- Clean rows: 492

## SQL queries

Open `sql/queries.sql` and run queries in pgAdmin to explore:

- PnL by symbol and category
- Win rate
- Window function example (`ROW_NUMBER`)
- Index usage (`EXPLAIN ANALYZE`)

## Example results (from SQL queries)

- Rows: raw = 500, clean = 492
- Category PnL:
  - crypto: +438.19 (258 trades)
  - forex: -85.88 (162 trades)
  - metals: -47.39 (72 trades)
- Best symbol by total PnL: BNBUSDT +512.78
- Index `idx_clean_symbol_time` verified with `EXPLAIN ANALYZE` (Bitmap Index Scan)

## Notes
- `.env` is not committed (contains local credentials).
- `.venv/` is not committed.