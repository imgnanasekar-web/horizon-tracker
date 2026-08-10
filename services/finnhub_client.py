"""Thin wrapper around the Finnhub free-tier REST API.

Every call is defensive: network errors, missing API keys, and non-200
responses (e.g. a free-tier plan not covering an endpoint) all resolve to
``None`` instead of raising, so the rest of the app can degrade gracefully
and fall back to other signals.
"""
import time

import requests

from config import FINNHUB_API_KEY

BASE_URL = "https://finnhub.io/api/v1"

# path+params -> (fetched_at, data)
_cache = {}
DEFAULT_TTL_SECONDS = 15 * 60


def has_api_key():
    return bool(FINNHUB_API_KEY)


def _cached_get(path, params, ttl=DEFAULT_TTL_SECONDS):
    if not FINNHUB_API_KEY:
        return None

    cache_key = (path, tuple(sorted(params.items())))
    now = time.time()
    cached = _cache.get(cache_key)
    if cached and (now - cached[0]) < ttl:
        return cached[1]

    query = dict(params)
    query["token"] = FINNHUB_API_KEY
    try:
        resp = requests.get(f"{BASE_URL}{path}", params=query, timeout=10)
        if resp.status_code != 200:
            return None
        data = resp.json()
    except (requests.RequestException, ValueError):
        return None

    _cache[cache_key] = (now, data)
    return data


def get_quote(symbol):
    """Current price snapshot: {c: current, d: change, dp: percent change, ...}"""
    data = _cached_get("/quote", {"symbol": symbol}, ttl=5 * 60)
    if not data or data.get("c") in (None, 0):
        return None
    return data


def get_price_target(symbol):
    """Analyst consensus price target. May be unavailable on the free tier
    for some symbols/plans -- callers must handle None."""
    data = _cached_get("/stock/price-target", {"symbol": symbol})
    if not data or not data.get("targetMean"):
        return None
    return data


def get_recommendation_trends(symbol):
    """Latest analyst buy/hold/sell breakdown."""
    data = _cached_get("/stock/recommendation", {"symbol": symbol})
    if isinstance(data, list) and data:
        return data[0]
    return None


def get_company_news(symbol, days=7):
    today = time.strftime("%Y-%m-%d")
    from_date = time.strftime("%Y-%m-%d", time.localtime(time.time() - days * 86400))
    data = _cached_get(
        "/company-news",
        {"symbol": symbol, "from": from_date, "to": today},
        ttl=30 * 60,
    )
    return data if isinstance(data, list) else []


def get_general_news(category="general"):
    data = _cached_get("/news", {"category": category}, ttl=30 * 60)
    return data if isinstance(data, list) else []


def get_company_profile(symbol):
    return _cached_get("/stock/profile2", {"symbol": symbol}, ttl=24 * 60 * 60)


def debug_raw_get(path, params):
    """Bypasses the cache/filtering to surface the exact status code and body
    Finnhub returns -- used only by the /api/debug route to diagnose which
    free-tier endpoints are actually available for this account."""
    if not FINNHUB_API_KEY:
        return {"error": "no API key configured"}
    query = dict(params)
    query["token"] = FINNHUB_API_KEY
    try:
        resp = requests.get(f"{BASE_URL}{path}", params=query, timeout=10)
        try:
            body = resp.json()
        except ValueError:
            body = resp.text[:300]
        return {"status_code": resp.status_code, "body": body}
    except requests.RequestException as e:
        return {"error": str(e)}
