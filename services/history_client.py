"""Free, keyless historical daily prices from Yahoo Finance's public chart API.

Used for momentum-based scoring (trailing 3-month return). No API key is
required, but Yahoo will rate-limit an IP that calls it too aggressively --
every call here is defensive and resolves to [] on any failure (timeout,
non-200, malformed payload, rate limit) so the rest of the app degrades to
"no momentum data" instead of crashing.
"""
import time

import requests

_cache = {}
CACHE_TTL_SECONDS = 60 * 60

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    )
}


def get_history(symbol, range_="6mo", interval="1d"):
    """Returns a list of {"Close": float} dicts, oldest first, or []."""
    cache_key = (symbol.upper(), range_, interval)
    now = time.time()
    cached = _cache.get(cache_key)
    if cached and (now - cached[0]) < CACHE_TTL_SECONDS:
        return cached[1]

    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol.upper()}"
    try:
        resp = requests.get(
            url,
            params={"range": range_, "interval": interval},
            headers=_HEADERS,
            timeout=10,
        )
        if resp.status_code != 200:
            return []
        data = resp.json()
    except (requests.RequestException, ValueError):
        return []

    try:
        result = data["chart"]["result"][0]
        closes = result["indicators"]["quote"][0]["close"]
    except (KeyError, IndexError, TypeError):
        return []

    rows = [{"Close": c} for c in closes if c is not None]
    _cache[cache_key] = (now, rows)
    return rows


def debug_raw_get(symbol, range_="6mo", interval="1d"):
    """Bypasses caching/parsing to surface the exact status code and body
    Yahoo returns -- used only by the /api/debug route."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol.upper()}"
    try:
        resp = requests.get(
            url, params={"range": range_, "interval": interval}, headers=_HEADERS, timeout=10
        )
        try:
            body = resp.json()
        except ValueError:
            body = resp.text[:300]
        return {"status_code": resp.status_code, "body": body}
    except requests.RequestException as e:
        return {"error": str(e)}
