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
the same network. It won't work over cellular data or a different WiFi network unless you deploy
it to a hosting provider — see the next section.

## Deploying it so it works anywhere (Render)

This repo is already deploy-ready for [Render](https://render.com)'s free tier: `requirements.txt`
includes `gunicorn` (a production WSGI server — Flask's own dev server isn't meant for that), and
`render.yaml` describes the service. Render's free web services don't require a credit card. The
trade-off: a free instance spins down after ~15 minutes idle, so the first request after a while
takes 30-50 seconds to wake up — fine for personal, occasional use.

The code is already committed to a local git repo (`git log` to confirm). To get it live:

1. **Create a GitHub account** at [github.com/signup](https://github.com/signup) if you don't have
   one already — this has to be done by you directly, not something that can be automated for you.
2. **Create a new empty repository** on GitHub (e.g. `horizon-tracker`) — don't initialize it with a
   README, since this project already has one.
3. **Push this code to it** — from inside `financial-tracker/`:

   ```bash
   git remote add origin https://github.com/<your-username>/horizon-tracker.git
   git branch -M main
   git push -u origin main
   ```

4. **Sign up at [render.com](https://render.com)** (you can sign in with your new GitHub account).
5. From the Render dashboard: **New → Blueprint**, connect the GitHub repo you just pushed. Render
   will read `render.yaml` and set up the web service automatically.
6. When prompted for the `FINNHUB_API_KEY` environment variable, paste in your Finnhub key (it's
   marked `sync: false` in `render.yaml` so Render asks for it rather than expecting it in the repo
   — your key never gets committed to git).
7. Deploy. Render gives you a public URL like `https://horizon-tracker.onrender.com` — open that on
   your iPhone in Safari and **Add to Home Screen** the same way as the local version, and it'll work
   from anywhere, not just your home WiFi.

**Note on the watchlist:** `data/watchlist.json` lives on Render's disk, which is ephemeral — it
survives spin-down/wake cycles but is wiped on every new deploy (e.g. after a `git push` of code
changes). Treat the hosted watchlist as separate from your local one; for anything you want to
survive redeploys long-term, a small persistent database would be the next upgrade, not set up here.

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
  current price. In practice, `/stock/price-target` requires a paid Finnhub plan (it returns 403 on
  the free tier), so for most users this will always fall back to the momentum-based method below.
  The code path is still there and will pick up a real analyst target automatically if you ever
  upgrade your Finnhub plan.
- **Fallback / commodities** — trailing 13-week (~3-month) price return, pulled from Finnhub's
  `/stock/metric` (basic financials) endpoint, which **is** available on the free tier for both
  stocks and ETFs. This is a historical extrapolation ("it moved X% over the last 3 months"), not a
  prediction — it's clearly labeled "momentum-based" in the UI so it isn't confused with analyst
  opinion. Gold/commodities always use this method since there's no such thing as an analyst price
  target for a commodity ETF.
- Commodities and CFDs are tracked via liquid, freely-quotable **ETF proxies** (e.g. `GLD` for
  gold, `SLV` for silver, `USO` for crude oil, `UNG` for natural gas, `PPLT` for platinum, `DBC`
  for a broad commodity basket) since free data providers don't expose real-time CFD pricing from
  specific brokers.
- We initially tried sourcing momentum from Yahoo Finance's public chart API, but it aggressively
  rate-limits requests from cloud hosting providers (Render included) — Finnhub's own endpoint
  turned out to be the reliable free option, and it doesn't require a second signup.

**Geopolitical risk:** a transparent keyword scan (war, sanctions, tariffs, conflict, elections,
OPEC decisions, etc.) over each asset's recent company news plus general market news headlines
from Finnhub. It is **not** a machine-learning sentiment model — it's a simple, inspectable
heuristic, and the UI always shows you exactly which headlines and keywords triggered a flag so
you can judge for yourself rather than trust an opaque score. Use it as a prompt to go read the
news, not as a definitive risk rating.

**Data sources:**
- [Finnhub](https://finnhub.io) (free tier) — everything: quotes, 13-week price return (momentum),
  analyst recommendations, company & market news. Analyst price targets are also fetched, but that
  specific endpoint needs a paid plan; the app just falls back gracefully if it's unavailable.

## Notes & limitations

- Free-tier data can lag real-time by minutes and occasionally omit analyst targets for some
  tickers — the app falls back gracefully and labels which method it used.
- Rate limits mean a full universe scan takes under a minute; watchlist refreshes are faster once
  results are cached (15–30 minute in-memory cache per data type).
- The watchlist is stored in `data/watchlist.json` on your Mac — it isn't synced anywhere else.
- Nothing here executes trades or connects to a brokerage — it's read-only research/tracking.
