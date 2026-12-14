import os
import time
import pandas as pd
from tvDatafeed import TvDatafeed, Interval

RAW_DIR = os.path.join("data", "raw")
FEATURES_DIR = os.path.join("data", "features")
MODELS_DIR = "models"
STOCK_MODELS_DIR = os.path.join(MODELS_DIR, "stocks")

for directory in [RAW_DIR, FEATURES_DIR, MODELS_DIR, STOCK_MODELS_DIR]:
    if not os.path.exists(directory):
        os.makedirs(directory, exist_ok=True)

NATIVE_INTERVALS = {
    "1m": Interval.in_1_minute,
    "3m": Interval.in_3_minute,
    "5m": Interval.in_5_minute,
    "15m": Interval.in_15_minute,
    "30m": Interval.in_30_minute,
    "45m": Interval.in_45_minute,
    "1h": Interval.in_1_hour,
    "2h": Interval.in_2_hour,
    "3h": Interval.in_3_hour,
    "4h": Interval.in_4_hour,
    "1d": Interval.in_daily,
    "1wk": Interval.in_weekly,
    "1mo": Interval.in_monthly
}

# Numeric ID For Each Timeframe So One LightGBM Model Understands Scale Differences
INTERVAL_ID_MAP = {name: idx for idx, name in enumerate(NATIVE_INTERVALS.keys())}

DEFAULT_NSE_STOCKS = [
"RELIANCE", "TCS", "HDFCBANK", "ICICIBANK", "INFY",
    "BHARTIARTL", "SBIN", "LT", "ITC", "HINDUNILVR",
    "AXISBANK", "KOTAKBANK", "BAJFINANCE", "MARUTI", "SUNPHARMA",
    "TITAN", "TATAMOTORS", "NTPC", "ULTRACEMCO", "ONGC",
    "ADANIENT", "ADANIPORTS", "WIPRO", "POWERGRID", "M&M",
    "TATASTEEL", "JSWSTEEL", "COALINDIA", "BAJAJFINSV", "TECHM",
    "HCLTECH", "GRASIM", "BRITANNIA", "HDFCLIFE", "DIVISLAB",
    "CIPLA", "EICHERMOT", "HEROMOTOCO", "BPCL", "DRREDDY",
    "SBILIFE", "SHREECEM", "INDUSINDBK", "VEDL", "TATACONSUM"
]



def get_raw_path(symbol: str, interval_str: str) -> str:
    clean_symbol = symbol.upper().replace('.NS', '').strip()    
    return os.path.join(RAW_DIR, f"{clean_symbol}_{interval_str}.parquet")


def load_raw_stock(symbol: str, interval_str: str):
    path = get_raw_path(symbol, interval_str)
    if os.path.exists(path):
        return pd.read_parquet(path)
    return None

def fetch_and_save_stock(
    symbol: str,
    interval_str: str = "15m",
    n_bars: int = 5000,
    exchange: str = "NSE",
    tv_client: TvDatafeed | None = None,
    retries: int = 2
) -> pd.DataFrame | None:
    if interval_str not in NATIVE_INTERVALS:
        raise ValueError(f"Unsupported interval '{interval_str}'. Choose from: {list(NATIVE_INTERVALS.keys())}")

    clean_symbol = symbol.upper().replace(".NS", "").strip()
    tv = tv_client if tv_client is not None else TvDatafeed()

    new_df = None
    for attempt in range(1, retries + 2):
        new_df = tv.get_hist(
            symbol=clean_symbol,
            exchange=exchange,
            interval=NATIVE_INTERVALS[interval_str],
            n_bars=min(int(n_bars), 5000)
        )
        if new_df is not None and not new_df.empty:
            break
        if attempt <= retries:
            print(f"[~] Retry {attempt}/{retries} for {clean_symbol} ({interval_str})...")
            time.sleep(2.5)
            tv = TvDatafeed()  # Refresh WebSocket session on timeout

    if new_df is None or new_df.empty:
        print(f"[!] No data returned for {clean_symbol} at interval {interval_str}.")
        return load_raw_stock(clean_symbol, interval_str)

    new_df = new_df[["open", "high", "low", "close", "volume"]].copy()
    new_df.index = pd.to_datetime(new_df.index)
    new_df.index.name = "datetime"

    existing_df = load_raw_stock(clean_symbol, interval_str)
    if existing_df is not None and not existing_df.empty:
        combined = pd.concat([existing_df, new_df])
        combined = combined[~combined.index.duplicated(keep="last")].sort_index()
    else:
        combined = new_df.sort_index()

    save_path = get_raw_path(clean_symbol, interval_str)
    combined.to_parquet(save_path)
    print(f"[+] Saved {clean_symbol} ({interval_str}): {len(combined)} total candles -> {save_path}")
    return combined


def build_initial_vault(
    stocks: list[str] = DEFAULT_NSE_STOCKS,
    intervals: list[str] = ["15m", "1h", "1d"],
    skip_existing: bool = True
):
    """Downloads and saves historical data, skipping files already present in data/raw/."""
    tv = TvDatafeed()
    total = len(stocks) * len(intervals)
    count = 0

    for sym in stocks:
        for tf in intervals:
            count += 1
            if skip_existing:
                existing = load_raw_stock(sym, tf)
                if existing is not None and not existing.empty:
                    print(f"[{count}/{total}] Skipping {sym} ({tf}) — already saved ({len(existing)} bars).")
                    continue

            print(f"[{count}/{total}] Fetching {sym} ({tf})...")
            try:
                fetch_and_save_stock(sym, interval_str=tf, n_bars=5000, tv_client=tv)
            except Exception as e:
                print(f"[!] Error on {sym} ({tf}): {e}")
            time.sleep(2.0)

if __name__ == "__main__":
    print("=== Building Local NSE Data Vault ===")
    build_initial_vault()
    print("=== Data Vault Build Complete ===")