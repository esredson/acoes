from typing import List, Optional, Dict
import os
import pandas as pd
import requests

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


def fetch_monthly_returns(
    tickers: List[str],
    brapi_token: Optional[str] = None,
    proxies: Optional[Dict[str, str]] = None,
) -> pd.DataFrame:
    """Fetch monthly percentage returns for the past year for each ticker using BRAPI.

    Returns a DataFrame indexed by YYYY-MM strings with columns per ticker,
    values are percentage changes (e.g., 3.5 for +3.5%).
    """
    os.makedirs(DATA_DIR, exist_ok=True)
    frames = []

    for t in tickers:
        # BRAPI uses raw tickers (e.g. PETR4), no .SA suffix
        t_raw = t.split(".")[0]
        
        # 1. Load local data
        df_local = _load_local_data(t_raw)
        
        # 2. Fetch new data (last 3 months)
        df_new = _fetch_brapi_daily_raw(t_raw, token=brapi_token, proxies=proxies)
        
        # 3. Merge and save
        df_combined = _merge_and_save(t_raw, df_local, df_new)
        
        # 4. Compute monthly returns
        s_returns = _compute_monthly_returns(df_combined, name=t)
        frames.append(s_returns)

    # Combine all tickers on the union of month labels
    if not frames:
        return pd.DataFrame()

    combined = pd.concat(frames, axis=1)
    # Sort months ascending
    combined = combined.sort_index()
    return combined


def _load_local_data(ticker: str) -> pd.DataFrame:
    """Load stored daily data for a ticker."""
    path = os.path.join(DATA_DIR, f"{ticker}.csv")
    if not os.path.exists(path):
        return pd.DataFrame()
    
    try:
        df = pd.read_csv(path, index_col="date", parse_dates=True)
        return df
    except Exception:
        return pd.DataFrame()


def _merge_and_save(ticker: str, old_df: pd.DataFrame, new_df: pd.DataFrame) -> pd.DataFrame:
    """Merge old and new data, deduplicate, and save to disk."""
    if new_df.empty and old_df.empty:
        return pd.DataFrame()
    
    if new_df.empty:
        combined = old_df
    elif old_df.empty:
        combined = new_df
    else:
        # Combine and drop duplicates based on index (date)
        combined = pd.concat([old_df, new_df])
        combined = combined[~combined.index.duplicated(keep='last')]
        combined = combined.sort_index()

    # Save to CSV
    path = os.path.join(DATA_DIR, f"{ticker}.csv")
    combined.to_csv(path)
    return combined


def _compute_monthly_returns(df: pd.DataFrame, name: str) -> pd.Series:
    """Compute monthly percentage returns from daily close data."""
    if df.empty or "close" not in df.columns:
        return pd.Series(dtype=float, name=name)

    # Aggregate to monthly last close
    monthly_close = df["close"].resample("ME").last()
    returns = monthly_close.pct_change() * 100.0
    returns = returns.dropna()
    returns.index = returns.index.strftime("%Y-%m")
    returns.name = name
    return returns


def _fetch_brapi_daily_raw(
    ticker_raw: str,
    token: Optional[str] = None,
    proxies: Optional[Dict[str, str]] = None,
) -> pd.DataFrame:
    """Fetch daily close prices from brapi.dev (last 3 months).

    Returns a DataFrame with DatetimeIndex and 'close' column.
    """
    url = f"https://brapi.dev/api/quote/{ticker_raw}"
    # Free/Basic plans limited to 3mo history
    params = {"range": "3mo", "interval": "1d"}
    headers = {"Authorization": f"Bearer {token}"} if token else None
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=12, proxies=proxies)
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return pd.DataFrame()

    results = data.get("results") or data.get("result") or []
    if not results:
        return pd.DataFrame()

    res0 = results[0]
    hist = (
        res0.get("historicalDataPrice")
        or res0.get("historicalData")
        or res0.get("prices")
        or []
    )
    if not hist:
        return pd.DataFrame()

    dfp = pd.DataFrame(hist)
    if "close" not in dfp.columns:
        return pd.DataFrame()

    # Parse dates if present
    if "date" in dfp.columns:
        try:
            # BRAPI returns unix timestamp for date
            dfp["date"] = pd.to_datetime(dfp["date"], unit='s', errors="coerce")
            dfp = dfp.set_index("date").sort_index()
            # Keep only close column
            return dfp[["close"]]
        except Exception:
            return pd.DataFrame()
    else:
        return pd.DataFrame()


