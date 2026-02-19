import os
import csv
import io
import psycopg2
from dotenv import load_dotenv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "data" / "trades.csv"

def main():
    load_dotenv()

    conn = psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=int(os.getenv("PGPORT", "5432")),
        dbname=os.getenv("PGDATABASE", "mini_sql_pipeline"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD", ""),
    )
    conn.autocommit = False

    with conn.cursor() as cur:
        # 1) Clear raw table so the script can be safely re-run
        cur.execute("TRUNCATE raw_trades;")

        # 2) COPY csv -> raw_trades
        if not CSV_PATH.exists():
            raise FileNotFoundError(f"CSV not found: {CSV_PATH}")

        buf = io.StringIO()
        with CSV_PATH.open("r", newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            writer = csv.writer(buf)
            header = next(reader)  # skip header
            for row in reader:
                writer.writerow(row)
        buf.seek(0)

        cur.copy_expert(
            """
            COPY raw_trades(trade_id,symbol,open_time,close_time,side,qty,open_price,close_price,fee_usdt)
            FROM STDIN WITH (FORMAT CSV)
            """,
            buf,
        )

        # 3) Populate symbols from raw_trades (simple categorization)
        cur.execute("""
            INSERT INTO symbols(symbol, category)
            SELECT DISTINCT r.symbol,
                   CASE
                     WHEN r.symbol IN ('EURUSD','GBPUSD') THEN 'forex'
                     WHEN r.symbol = 'XAUUSD' THEN 'metals'
                     ELSE 'crypto'
                   END AS category
            FROM raw_trades r
            WHERE r.symbol IS NOT NULL AND r.symbol <> ''
            ON CONFLICT (symbol) DO NOTHING;
        """)

        # 4) Rebuild clean_trades from raw: de-dup + validation + calculations
        cur.execute("TRUNCATE clean_trades;")

        # De-dup rule: if trade_id repeats, keep the record with the latest close_time (by timestamp)
        # Filters: side must be LONG/SHORT, qty/prices must be present and > 0, duration must be >= 0
        cur.execute("""
            WITH dedup AS (
              SELECT DISTINCT ON (trade_id)
                trade_id, symbol, open_time, close_time, side, qty, open_price, close_price, fee_usdt
              FROM raw_trades
              WHERE trade_id IS NOT NULL AND trade_id <> ''
              ORDER BY trade_id, (to_timestamp(close_time, 'YYYY-MM-DD HH24:MI:SS')) DESC
            ),
            typed AS (
              SELECT
                trade_id,
                symbol,
                to_timestamp(open_time,  'YYYY-MM-DD HH24:MI:SS') AS open_ts,
                to_timestamp(close_time, 'YYYY-MM-DD HH24:MI:SS') AS close_ts,
                upper(side) AS side_u,
                NULLIF(qty,'')::numeric AS qty_n,
                NULLIF(open_price,'')::numeric AS open_n,
                NULLIF(close_price,'')::numeric AS close_n,
                COALESCE(NULLIF(fee_usdt,''), '0')::numeric AS fee_n
              FROM dedup
            )
            INSERT INTO clean_trades(trade_id, symbol, open_time, close_time, side, qty, open_price, close_price, fee_usdt, pnl_usdt, duration_sec)
            SELECT
              t.trade_id,
              t.symbol,
              t.open_ts,
              t.close_ts,
              t.side_u,
              t.qty_n,
              t.open_n,
              t.close_n,
              t.fee_n,
              CASE
                WHEN t.side_u = 'LONG'  THEN (t.close_n - t.open_n) * t.qty_n - t.fee_n
                WHEN t.side_u = 'SHORT' THEN (t.open_n - t.close_n) * t.qty_n - t.fee_n
              END AS pnl_usdt,
              EXTRACT(EPOCH FROM (t.close_ts - t.open_ts))::int AS duration_sec
            FROM typed t
            WHERE
              t.symbol IS NOT NULL AND t.symbol <> ''
              AND t.side_u IN ('LONG','SHORT')
              AND t.qty_n IS NOT NULL AND t.qty_n > 0
              AND t.open_n IS NOT NULL AND t.open_n > 0
              AND t.close_n IS NOT NULL AND t.close_n > 0
              AND t.open_ts IS NOT NULL
              AND t.close_ts IS NOT NULL
              AND t.close_ts >= t.open_ts
              AND EXISTS (SELECT 1 FROM symbols s WHERE s.symbol = t.symbol);
        """)

        # 5) Quality stats
        cur.execute("SELECT COUNT(*) FROM raw_trades;")
        raw_count = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM clean_trades;")
        clean_count = cur.fetchone()[0]

        cur.execute("""
            SELECT COUNT(*) FROM (
              SELECT trade_id FROM raw_trades
              GROUP BY trade_id
              HAVING COUNT(*) > 1
            ) x;
        """)
        dup_ids = cur.fetchone()[0]

        conn.commit()

    print("✅ Loaded into Postgres")
    print("Raw rows:", raw_count)
    print("Duplicate trade_id (count):", dup_ids)
    print("Clean rows:", clean_count)
    print("DB:", os.getenv("PGDATABASE"))

    conn.close()

if __name__ == "__main__":
    main()