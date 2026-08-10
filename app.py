import json
import os
import time

from flask import Flask, jsonify, render_template, request

from config import PORT
from services import finnhub_client, history_client, scoring, watchlist_store

app = Flask(__name__)

UNIVERSE_PATH = os.path.join(os.path.dirname(__file__), "data", "universe.json")
with open(UNIVERSE_PATH) as f:
    UNIVERSE = json.load(f)

# Stay comfortably under Finnhub's free-tier 60 req/min limit when a scan
# fans out across many symbols.
RATE_LIMIT_DELAY_SECONDS = 1.1


def build_asset_result(symbol, name, asset_type):
    quote = finnhub_client.get_quote(symbol)
    history = history_client.get_history(symbol)
    momentum_3m = scoring.momentum_return_pct(history)

    result = {
        "symbol": symbol,
        "name": name,
        "type": asset_type,
        "price": quote.get("c") if quote else None,
        "dayChangePct": quote.get("dp") if quote else None,
        "momentum3mPct": momentum_3m,
        "forecastUpsidePct": None,
        "forecastMethod": None,
        "analystCount": None,
        "recommendation": None,
        "geoRisk": {"score": 0, "level": "Low", "matched_keywords": [], "matched_headlines": []},
        "meetsThreshold": False,
        "dataAvailable": bool(quote),
        "lastUpdated": int(time.time()),
    }

    headlines = []

    if asset_type == "stock":
        price_target = finnhub_client.get_price_target(symbol)
        rec = finnhub_client.get_recommendation_trends(symbol)

        upside = scoring.analyst_upside_pct(quote, price_target)
        if upside is not None:
            result["forecastUpsidePct"] = upside
            result["forecastMethod"] = "analyst_target"
            result["analystCount"] = price_target.get("numberOfAnalysts")
        elif momentum_3m is not None:
            result["forecastUpsidePct"] = momentum_3m
            result["forecastMethod"] = "momentum_fallback"

        if rec:
            result["recommendation"] = {
                "strongBuy": rec.get("strongBuy"),
                "buy": rec.get("buy"),
                "hold": rec.get("hold"),
                "sell": rec.get("sell"),
                "strongSell": rec.get("strongSell"),
            }

        news = finnhub_client.get_company_news(symbol)
        headlines = [n.get("headline", "") for n in news[:20]]
    else:
        # Commodities / CFD proxies have no analyst price targets, so
        # momentum is the only available forward-looking signal here.
        if momentum_3m is not None:
            result["forecastUpsidePct"] = momentum_3m
            result["forecastMethod"] = "momentum"

    general_headlines = [n.get("headline", "") for n in finnhub_client.get_general_news()[:30]]
    result["geoRisk"] = scoring.geo_risk_score(headlines + general_headlines)

    if result["forecastUpsidePct"] is not None and result["forecastUpsidePct"] >= 10:
        result["meetsThreshold"] = True

    return result


def _sort_key(r):
    upside = r["forecastUpsidePct"]
    return (upside is None, -(upside if upside is not None else 0))


@app.route("/")
def index():
    return render_template("index.html", has_api_key=finnhub_client.has_api_key())


@app.route("/api/config")
def api_config():
    return jsonify({"hasApiKey": finnhub_client.has_api_key()})


@app.route("/api/debug/<symbol>")
def api_debug(symbol):
    """Temporary diagnostic route: surfaces exactly what Finnhub's
    price-target endpoint and Yahoo's chart endpoint return for a symbol,
    to distinguish a plan restriction (403/402) from a transient/rate-limit
    failure. Not linked from the UI."""
    return jsonify({
        "price_target": finnhub_client.debug_raw_get("/stock/price-target", {"symbol": symbol}),
        "recommendation": finnhub_client.debug_raw_get("/stock/recommendation", {"symbol": symbol}),
        "candle": finnhub_client.debug_raw_get(
            "/stock/candle",
            {"symbol": symbol, "resolution": "D", "from": int(time.time()) - 180 * 86400, "to": int(time.time())},
        ),
        "metric": finnhub_client.debug_raw_get("/stock/metric", {"symbol": symbol, "metric": "all"}),
        "yahoo_history": history_client.debug_raw_get(symbol),
    })


@app.route("/api/screen")
def api_screen():
    results = []
    for item in UNIVERSE:
        results.append(build_asset_result(item["symbol"], item["name"], item["type"]))
        time.sleep(RATE_LIMIT_DELAY_SECONDS)
    results.sort(key=_sort_key)
    return jsonify({"results": results, "generatedAt": int(time.time())})


@app.route("/api/watchlist", methods=["GET"])
def api_get_watchlist():
    items = watchlist_store.load()
    results = []
    for item in items:
        results.append(build_asset_result(item["symbol"], item["name"], item["type"]))
        time.sleep(RATE_LIMIT_DELAY_SECONDS)
    results.sort(key=_sort_key)
    return jsonify({"results": results, "generatedAt": int(time.time())})


@app.route("/api/watchlist", methods=["POST"])
def api_add_watchlist():
    payload = request.get_json(force=True, silent=True) or {}
    symbol = (payload.get("symbol") or "").upper().strip()
    name = (payload.get("name") or symbol).strip()
    asset_type = payload.get("type") or "stock"
    if asset_type not in ("stock", "commodity"):
        asset_type = "stock"
    if not symbol:
        return jsonify({"error": "symbol is required"}), 400
    added = watchlist_store.add(symbol, name, asset_type)
    if not added:
        return jsonify({"error": f"{symbol} is already on your watchlist"}), 409
    return jsonify({"ok": True})


@app.route("/api/watchlist/<symbol>", methods=["DELETE"])
def api_remove_watchlist(symbol):
    watchlist_store.remove(symbol.upper())
    return jsonify({"ok": True})


if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(host="0.0.0.0", port=PORT, debug=debug)
