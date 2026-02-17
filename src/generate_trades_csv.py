import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUT = DATA_DIR / "trades.csv"

N = 500
SEED = 42

SYMBOLS = [
    ("BTCUSDT", "crypto", 43000, 0.012),
    ("ETHUSDT", "crypto", 2300,  0.018),
    ("SOLUSDT", "crypto", 95,    0.030),
    ("EURUSD",  "forex",  1.085, 0.0012),
    ("XAUUSD",  "metals", 2030,  0.0020),
    ("BNBUSDT", "crypto", 320,   0.020),
    ("GBPUSD",  "forex",  1.265, 0.0015),
]

def fmt_dt(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")

def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))

def main():
    random.seed(SEED)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    start = datetime(2026, 2, 1, 9, 0, 0)

    rows = []
    for i in range(1, N + 1):
        trade_id = f"T{i:04d}"

        symbol, category, base_price, vol = random.choice(SYMBOLS)
        side = random.choice(["LONG", "SHORT"])

        # time
        open_dt = start + timedelta(minutes=random.randint(0, 60 * 24 * 14))  # within ~2 weeks
        duration_sec = random.randint(30, 2400)  # 0.5 min to 40 min
        close_dt = open_dt + timedelta(seconds=duration_sec)

        # prices
        open_price = base_price * (1 + random.uniform(-vol, vol))
        # move close in direction with noise
        move = random.uniform(-vol, vol) * 0.8
        close_price = open_price * (1 + move)

        # qty scales by instrument
        if "USDT" in symbol and symbol.endswith("USDT") and symbol != "XAUUSD":
            # crypto
            if symbol == "BTCUSDT":
                qty = random.uniform(0.002, 0.05)
            elif symbol == "ETHUSDT":
                qty = random.uniform(0.05, 0.8)
            else:
                qty = random.uniform(0.5, 15)
        elif symbol in ("EURUSD", "GBPUSD"):
            qty = random.choice([1000, 2000, 5000, 10000])  # units
        else:  # XAUUSD
            qty = random.choice([1, 2, 5])

        # simple fee model
        fee_usdt = abs(open_price * qty) * random.uniform(0.00005, 0.0002)

        row = {
            "trade_id": trade_id,
            "symbol": symbol,
            "open_time": fmt_dt(open_dt),
            "close_time": fmt_dt(close_dt),
            "side": side,
            "qty": f"{qty:.8f}".rstrip("0").rstrip("."),
            "open_price": f"{open_price:.8f}".rstrip("0").rstrip("."),
            "close_price": f"{close_price:.8f}".rstrip("0").rstrip("."),
            "fee_usdt": f"{fee_usdt:.6f}".rstrip("0").rstrip("."),
        }
        rows.append(row)

    # Inject a few "bad" rows for cleaning demo (about 2%)
    bad_count = max(8, int(N * 0.02))
    for _ in range(bad_count):
        kind = random.choice(["dup_id", "empty_fee", "bad_side", "negative_duration", "missing_price"])
        idx = random.randint(0, len(rows) - 1)

        if kind == "dup_id":
            # duplicate trade_id from some earlier row
            src = random.choice(rows[: max(1, idx)])
            rows[idx]["trade_id"] = src["trade_id"]

        elif kind == "empty_fee":
            rows[idx]["fee_usdt"] = ""

        elif kind == "bad_side":
            rows[idx]["side"] = "BUY"  # invalid for our clean table

        elif kind == "negative_duration":
            # close_time earlier than open_time
            ot = datetime.strptime(rows[idx]["open_time"], "%Y-%m-%d %H:%M:%S")
            rows[idx]["close_time"] = fmt_dt(ot - timedelta(seconds=random.randint(10, 600)))

        elif kind == "missing_price":
            rows[idx]["open_price"] = ""

    # Write CSV
    fieldnames = ["trade_id","symbol","open_time","close_time","side","qty","open_price","close_price","fee_usdt"]
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    print(f"Generated {len(rows)} rows -> {OUT}")
    print(f"Bad rows injected (approx): {bad_count}")
    print("Tip: keep this file as-is for ETL cleaning demo.")

if __name__ == "__main__":
    main()