-- Mini SQL Pipeline schema: raw -> clean + dictionary table

DROP TABLE IF EXISTS clean_trades;
DROP TABLE IF EXISTS raw_trades;
DROP TABLE IF EXISTS symbols;

-- Dictionary table for JOIN + normalization
CREATE TABLE symbols (
  symbol TEXT PRIMARY KEY,
  category TEXT NOT NULL
);

-- Raw (staging) table: keep everything as text to avoid load failures on bad rows
CREATE TABLE raw_trades (
  trade_id TEXT,
  symbol TEXT,
  open_time TEXT,
  close_time TEXT,
  side TEXT,
  qty TEXT,
  open_price TEXT,
  close_price TEXT,
  fee_usdt TEXT
);

-- Clean table: typed + validated + calculated fields
CREATE TABLE clean_trades (
  trade_id TEXT PRIMARY KEY,
  symbol TEXT NOT NULL REFERENCES symbols(symbol),
  open_time TIMESTAMP NOT NULL,
  close_time TIMESTAMP NOT NULL,
  side TEXT NOT NULL CHECK (side IN ('LONG','SHORT')),
  qty NUMERIC(18,8) NOT NULL,
  open_price NUMERIC(18,8) NOT NULL,
  close_price NUMERIC(18,8) NOT NULL,
  fee_usdt NUMERIC(18,8) NOT NULL DEFAULT 0,
  pnl_usdt NUMERIC(18,8) NOT NULL,
  duration_sec INTEGER NOT NULL
);

-- Index for common queries: symbol + time range
CREATE INDEX idx_clean_symbol_time ON clean_trades(symbol, open_time);