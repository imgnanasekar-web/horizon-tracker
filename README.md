# Horizon — Financial Forecast Tracker

A self-hosted dashboard that screens stocks, gold, and other commodity/CFD proxies
for **3-month forecast upside of 10%+**, factoring in a geopolitical risk signal.
Runs as a local web server on your Mac; open it from your MacBook or your phone
over the same WiFi network.

**This is a screening tool, not financial advice.** See [Methodology](#methodology) below.

## Setup

1. Activate the virtual environment and install dependencies (already done once, but if you're re-setting up):

   ```bash
   cd financial-tracker
   python3 -m venv venv
   ./venv/bin/pip install -r requirements.txt
   ```

2. Get a **free** API key at [finnhub.io/register](https://finnhub.io/register) — this powers live quotes,
   analyst price targets, analyst recommendations, and news. (Free tier: 60 requests/minute.)

3. Copy the env template and paste in your key:

   ```bash
   cp .env.example .env
   ```

   Then edit `.env` and set `FINNHUB_API_KEY=your_actual_key`.

4. Run the server:

   ```bash
   ./venv/bin/python app.py
   ```

5. Open **http://localhost:5050** on your Mac.

## Using it from your phone

1. Make sure your phone is on the **same WiFi network** as your Mac.
2. Find your Mac's local IP address:

   ```bash
   ipconfig getifaddr en0
   ```

   (If that returns nothing, try `en1`, or check System Settings → WiFi → Details → TCP/IP.)

3. On your phone's browser, go to `http://<that-ip>:5050` (e.g. `http://192.168.1.42:5050`).

This only works while your Mac is on and the server is running, and while both devices share
the same network. It won't work over cellular data or a different WiFi network — for that you'd
need to deploy it to a hosting provider (e.g. Render, Fly.io, a VPS), which isn't set up here.

## What it does

- **My Watchlist** — a small set of tickers you track directly, add/remove ticker.
- **Screen Universe** — scans a curated list of ~24 large-cap stocks and 6 commodity ETF proxies
  (`data/universe.json`) and surfaces anything forecasted at 10%+ upside over the next 3 months.
  A full scan is throttled to ~1 request/sec to stay under Finnhub's free-tier rate limit, so it
  takes roughly 30–60 seconds. Edit `data/universe.json` to change which tickers get screened.

Every asset card shows current price, day change, the 3-month forecast, and a geopolitical risk
badge. Tap/click a card for details: analyst buy/hold/sell breakdown and the actual headlines that
triggered the geopolitical risk flag.

## Methodology

**Forecast (10%+ threshold):**
- **Stocks** — primarily the upside implied by Finnhub's analyst consensus mean price target vs.
  current price. If no analyst target is available for a ticker, falls back to trailing 3-month
  price momentum (labeled "momentum-based" in the UI so it's not confused with analyst opinion).
- **Gold / commodities / CFD proxies** — there is no such thing as an analyst price target for a
  commodity ETF, so these are scored purely on trailing 3-month price momentum. This is a
  historical extrapolation, not a prediction — treat it as weaker signal than the stock analyst
  targets.
- Commodities and CFDs are tracked via liquid, freely-quotable **ETF proxies** (e.g. `GLD` for
  gold, `SLV` for silver, `USO` for crude oil, `UNG` for natural gas, `PPLT` for platinum, `DBC`
  for a broad commodity basket) since free data providers don't expose real-time CFD pricing from
  specific brokers.

**Geopolitical risk:** a transparent keyword scan (war, sanctions, tariffs, conflict, elections,
OPEC decisions, etc.) over each asset's recent company news plus general market news headlines
from Finnhub. It is **not** a machine-learning sentiment model — it's a simple, inspectable
heuristic, and the UI always shows you exactly which headlines and keywords triggered a flag so
you can judge for yourself rather than trust an opaque score. Use it as a prompt to go read the
news, not as a definitive risk rating.

**Data sources:**
- [Finnhub](https://finnhub.io) (free tier) — quotes, analyst price targets, analyst
  recommendations, company & market news.
- [Yahoo Finance public chart API](https://query1.finance.yahoo.com) (free, no key required) —
  historical daily prices for momentum calculations. This endpoint is unofficial and can
  rate-limit an IP that calls it too aggressively; the app treats that as "no momentum data
  available" rather than failing.

## Notes & limitations

- Free-tier data can lag real-time by minutes and occasionally omit analyst targets for some
  tickers — the app falls back gracefully and labels which method it used.
- Rate limits mean a full universe scan takes under a minute; watchlist refreshes are faster once
  results are cached (15–30 minute in-memory cache per data type).
- The watchlist is stored in `data/watchlist.json` on your Mac — it isn't synced anywhere else.
- Nothing here executes trades or connects to a brokerage — it's read-only research/tracking.
