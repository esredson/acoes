import os
from typing import List, Optional, Dict
import yaml

DEFAULT_CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.yaml")


def load_series(config_path: str = DEFAULT_CONFIG_PATH) -> Dict[str, List[str]]:
    """Load ticker series from YAML config.

    Returns a dictionary where keys are series names and values are lists of cleaned tickers.
    """
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    series_raw = data.get("Series")
    # Backward compatibility: if "Tickers" is present but "Series" is not
    if not series_raw:
        tickers_raw = data.get("Tickers") or data.get("tickers")
        if tickers_raw and isinstance(tickers_raw, list):
            series_raw = {"Default": tickers_raw}
        else:
            raise ValueError("Config must contain 'Series' dictionary or 'Tickers' list.")

    result = {}
    for name, tickers in series_raw.items():
        if not isinstance(tickers, list):
            continue
            
        cleaned = []
        seen = set()
        for t in tickers:
            if not isinstance(t, str):
                continue
            t = t.strip().upper()
            if not t:
                continue
            # For BRAPI, we use raw tickers (e.g. PETR4), no .SA suffix needed
            if t.endswith(".SA"):
                t = t[:-3]
            if t not in seen:
                cleaned.append(t)
                seen.add(t)
        
        if cleaned:
            result[name] = cleaned
            
    return result


def _load_raw(config_path: str = DEFAULT_CONFIG_PATH) -> Dict:
    if not os.path.exists(config_path):
        return {}
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_brapi_key(config_path: str = DEFAULT_CONFIG_PATH) -> Optional[str]:
    """Load BRAPI API key (token) from config.

    Supports keys: 'BrapiApiKey' or 'brapi_api_key'. Returns None if missing.
    """
    data = _load_raw(config_path)
    key = data.get("BrapiApiKey") or data.get("brapi_api_key")
    return str(key).strip() if key else None


def load_proxies(config_path: str = DEFAULT_CONFIG_PATH) -> Optional[Dict[str, str]]:
    data = _load_raw(config_path)
    http = data.get("HTTPProxy") or data.get("http_proxy")
    https = data.get("HTTPSProxy") or data.get("https_proxy")
    proxies = {}
    if http:
        proxies["http"] = str(http).strip()
    if https:
        proxies["https"] = str(https).strip()
    return proxies or None
