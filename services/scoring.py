"""Forecast and risk scoring.

Two independent, clearly-labeled signals feed the "10%+ in 3 months" flag:

1. Analyst consensus price target upside -- real analyst opinion, not a
   model we invented. Requires a Finnhub plan with price-target access; on
   the free tier this will usually be unavailable and callers should expect
   None.
2. Trailing 13-week (~3-month) price return from Finnhub's basic-financials
   endpoint, used as a fallback for stocks without price-target access and
   as the primary signal for commodities/CFD proxies (which have no analyst
   price targets at all). This is a historical extrapolation, not a
   prediction.

Geopolitical risk is a transparent keyword scan over recent headlines, not a
sentiment model -- matched headlines are always returned so the user can
judge the signal themselves rather than trust an opaque score.
"""

GEO_KEYWORDS = [
    "war", "sanction", "tariff", "conflict", "invasion", "ceasefire",
    "coup", "embargo", "trade war", "missile", "nuclear", "protest",
    "regime", "geopolit", "opec", "election", "military", "strike",
    "border dispute", "occupation", "blockade", "unrest", "crisis",
    "hostage", "airstrike", "troop", "insurgency",
]


def analyst_upside_pct(quote, price_target):
    """Upside implied by the analyst mean target vs current price, or None."""
    if not quote or not price_target:
        return None
    current = quote.get("c")
    target = price_target.get("targetMean")
    if not current or not target:
        return None
    return round((target - current) / current * 100, 2)


def momentum_return_pct(basic_financials):
    """Trailing 13-week (~3-month) price return from Finnhub's basic
    financials metric block, or None if unavailable for this symbol."""
    if not basic_financials:
        return None
    value = basic_financials.get("13WeekPriceReturnDaily")
    if value is None:
        return None
    return round(value, 2)


def geo_risk_score(headlines):
    """Keyword-scan a list of headline strings for geopolitical risk terms."""
    hit_keywords = set()
    matched_headlines = []
    for headline in headlines:
        if not headline:
            continue
        lower = headline.lower()
        for kw in GEO_KEYWORDS:
            if kw in lower:
                hit_keywords.add(kw)
                if headline not in matched_headlines:
                    matched_headlines.append(headline)
                break

    score = min(len(hit_keywords) * 12, 100)
    if score >= 60:
        level = "High"
    elif score >= 25:
        level = "Medium"
    else:
        level = "Low"

    return {
        "score": score,
        "level": level,
        "matched_keywords": sorted(hit_keywords),
        "matched_headlines": matched_headlines[:5],
    }
