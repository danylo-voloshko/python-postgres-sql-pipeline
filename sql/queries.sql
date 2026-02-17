-- Mini SQL Pipeline - showcase queries
-- DB: mini_sql_pipeline

-- Q1. Row counts (raw vs clean)
SELECT 'raw' AS t, COUNT(*) FROM raw_trades
UNION ALL
SELECT 'clean' AS t, COUNT(*) FROM clean_trades;

-- Q2. Total PnL
SELECT COUNT(*) AS trades, ROUND(SUM(pnl_usdt), 2) AS total_pnl
FROM clean_trades;

-- Q3. PnL by symbol
SELECT symbol, COUNT(*) trades, ROUND(SUM(pnl_usdt), 2) pnl
FROM clean_trades
GROUP BY symbol
ORDER BY pnl DESC;

-- Q4. Win rate by symbol
SELECT
  symbol,
  COUNT(*) AS trades,
  ROUND(100.0 * SUM(CASE WHEN pnl_usdt > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS winrate_pct
FROM clean_trades
GROUP BY symbol
ORDER BY winrate_pct DESC;

-- Q5. HAVING: symbols with at least 60 trades
SELECT symbol, COUNT(*) trades
FROM clean_trades
GROUP BY symbol
HAVING COUNT(*) >= 60
ORDER BY trades DESC;

-- Q6. JOIN: category-level results
SELECT s.category, COUNT(*) trades, ROUND(SUM(c.pnl_usdt), 2) pnl
FROM clean_trades c
JOIN symbols s ON s.symbol = c.symbol
GROUP BY s.category
ORDER BY trades DESC;

-- Q7. Window function: best trade per symbol
SELECT *
FROM (
  SELECT
    trade_id,
    symbol,
    pnl_usdt,
    ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY pnl_usdt DESC) AS rn
  FROM clean_trades
) t
WHERE rn = 1
ORDER BY pnl_usdt DESC;

-- Q8. Average duration (sec) by symbol
SELECT symbol, ROUND(AVG(duration_sec), 1) AS avg_duration_sec
FROM clean_trades
GROUP BY symbol
ORDER BY avg_duration_sec DESC;

-- Q9. Filter all BTCUSDT trades between 2026-02-05 and 2026-02-10 ordered by open_time
SELECT *
FROM clean_trades
WHERE symbol='BTCUSDT'
  AND open_time >= '2026-02-05'::timestamp
  AND open_time <  '2026-02-10'::timestamp
ORDER BY open_time;

-- Q10. Index usage example (symbol + time range)
EXPLAIN ANALYZE
SELECT *
FROM clean_trades
WHERE symbol = 'BTCUSDT'
  AND open_time >= '2026-02-05'::timestamp
  AND open_time <  '2026-02-10'::timestamp
ORDER BY open_time;