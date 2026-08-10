const state = {
  watchlist: [],
  screen: [],
};

function $(sel, root = document) {
  return root.querySelector(sel);
}

function fmtPrice(v) {
  if (v === null || v === undefined) return "—";
  return "$" + v.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

function fmtPct(v) {
  if (v === null || v === undefined) return "—";
  const sign = v > 0 ? "+" : "";
  return `${sign}${v.toFixed(2)}%`;
}

function pctClass(v) {
  if (v === null || v === undefined) return "neu";
  return v > 0 ? "pos" : v < 0 ? "neg" : "neu";
}

function forecastMethodLabel(method) {
  switch (method) {
    case "analyst_target": return "Analyst consensus price target";
    case "momentum_fallback": return "Momentum-based (no analyst coverage)";
    case "momentum": return "Momentum-based (no analyst targets for commodities)";
    default: return "Insufficient data";
  }
}

function relativeTime(unixSeconds) {
  if (!unixSeconds) return "";
  const diff = Math.max(0, Math.floor(Date.now() / 1000) - unixSeconds);
  if (diff < 60) return "just now";
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  return `${Math.floor(diff / 3600)}h ago`;
}

function assetCard(asset, opts) {
  const card = document.createElement("div");
  card.className = "asset-card" + (asset.meetsThreshold ? " meets-threshold" : "");

  const head = document.createElement("div");
  head.className = "asset-card-head";
  head.innerHTML = `
    <div>
      <div class="asset-symbol">${asset.symbol}</div>
      <div class="asset-name">${asset.name || ""}</div>
    </div>
    <div style="display:flex; align-items:center; gap:0.4rem;">
      <span class="asset-type-badge">${asset.type}</span>
    </div>
  `;
  card.appendChild(head);

  if (opts.removable) {
    const removeBtn = document.createElement("button");
    removeBtn.className = "remove-btn";
    removeBtn.textContent = "✕";
    removeBtn.title = "Remove from watchlist";
    removeBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      removeFromWatchlist(asset.symbol);
    });
    head.appendChild(removeBtn);
  }

  if (!asset.dataAvailable) {
    const noData = document.createElement("div");
    noData.className = "no-data";
    noData.style.marginTop = "0.5rem";
    noData.textContent = "No live data available (check API key / rate limits).";
    card.appendChild(noData);
  } else {
    const priceRow = document.createElement("div");
    priceRow.className = "asset-price-row";
    priceRow.innerHTML = `
      <span class="asset-price">${fmtPrice(asset.price)}</span>
      <span class="asset-day-change ${pctClass(asset.dayChangePct)}">${fmtPct(asset.dayChangePct)} today</span>
    `;
    card.appendChild(priceRow);
  }

  const forecastRow = document.createElement("div");
  forecastRow.className = "asset-forecast-row";
  forecastRow.innerHTML = `
    <div class="forecast-value ${pctClass(asset.forecastUpsidePct)}">${fmtPct(asset.forecastUpsidePct)} 3-mo forecast</div>
    <div class="forecast-method">${forecastMethodLabel(asset.forecastMethod)}${asset.analystCount ? ` · ${asset.analystCount} analysts` : ""}</div>
  `;
  card.appendChild(forecastRow);

  const badgeRow = document.createElement("div");
  badgeRow.className = "badge-row";
  if (asset.meetsThreshold) {
    const tb = document.createElement("span");
    tb.className = "threshold-badge";
    tb.textContent = "10%+ candidate";
    badgeRow.appendChild(tb);
  }
  const geo = document.createElement("span");
  geo.className = `geo-badge ${asset.geoRisk.level}`;
  geo.textContent = `Geo risk: ${asset.geoRisk.level}`;
  badgeRow.appendChild(geo);
  card.appendChild(badgeRow);

  card.addEventListener("click", () => openDetail(asset));

  return card;
}

function openDetail(asset) {
  const modal = $("#detail-modal");
  const body = $("#modal-body");

  const recHtml = asset.recommendation
    ? `<div class="modal-section-title">Analyst recommendations</div>
       <p>Strong Buy: ${asset.recommendation.strongBuy ?? "—"} · Buy: ${asset.recommendation.buy ?? "—"} ·
       Hold: ${asset.recommendation.hold ?? "—"} · Sell: ${asset.recommendation.sell ?? "—"} ·
       Strong Sell: ${asset.recommendation.strongSell ?? "—"}</p>`
    : "";

  const headlinesHtml = asset.geoRisk.matched_headlines.length
    ? `<div class="modal-section-title">Headlines flagged for geopolitical risk</div>
       <ul>${asset.geoRisk.matched_headlines.map((h) => `<li>${h}</li>`).join("")}</ul>
       <p style="color:var(--text-dim); font-size:0.78rem;">Matched keywords: ${asset.geoRisk.matched_keywords.join(", ")}</p>`
    : `<div class="modal-section-title">Geopolitical risk</div><p style="color:var(--text-dim); font-size:0.85rem;">No elevated-risk headlines detected recently.</p>`;

  body.innerHTML = `
    <h3>${asset.symbol} — ${asset.name || ""}</h3>
    <p>${fmtPrice(asset.price)} <span class="${pctClass(asset.dayChangePct)}">${fmtPct(asset.dayChangePct)} today</span></p>
    <div class="modal-section-title">3-month forecast</div>
    <p class="${pctClass(asset.forecastUpsidePct)}" style="font-size:1.1rem; font-weight:700;">${fmtPct(asset.forecastUpsidePct)}</p>
    <p style="color:var(--text-dim); font-size:0.82rem;">${forecastMethodLabel(asset.forecastMethod)}${asset.analystCount ? ` (${asset.analystCount} analysts)` : ""}</p>
    <p style="color:var(--text-dim); font-size:0.82rem;">Trailing 3-month momentum for reference: ${fmtPct(asset.momentum3mPct)}</p>
    ${recHtml}
    ${headlinesHtml}
    <p style="color:var(--text-dim); font-size:0.75rem; margin-top:1rem;">Last updated ${relativeTime(asset.lastUpdated)}. Not financial advice.</p>
  `;
  modal.classList.remove("hidden");
}

$("#modal-close").addEventListener("click", () => $("#detail-modal").classList.add("hidden"));
$("#detail-modal").addEventListener("click", (e) => {
  if (e.target.id === "detail-modal") $("#detail-modal").classList.add("hidden");
});

function renderGrid(containerId, assets, opts) {
  const container = $("#" + containerId);
  container.innerHTML = "";
  if (!assets.length) {
    container.innerHTML = `<p class="no-data">Nothing to show yet.</p>`;
    return;
  }
  assets.forEach((asset) => container.appendChild(assetCard(asset, opts)));
}

async function loadWatchlist() {
  const statusEl = $("#watchlist-status");
  statusEl.textContent = "Loading watchlist…";
  statusEl.classList.remove("error");
  try {
    const res = await fetch("/api/watchlist");
    const data = await res.json();
    state.watchlist = data.results || [];
    renderGrid("watchlist-results", state.watchlist, { removable: true });
    statusEl.textContent = state.watchlist.length
      ? `Updated ${relativeTime(data.generatedAt)}`
      : "Your watchlist is empty — add a ticker above.";
  } catch (err) {
    statusEl.textContent = "Failed to load watchlist.";
    statusEl.classList.add("error");
  }
}

async function removeFromWatchlist(symbol) {
  await fetch(`/api/watchlist/${symbol}`, { method: "DELETE" });
  loadWatchlist();
}

$("#add-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const symbolInput = $("#add-symbol");
  const typeSelect = $("#add-type");
  const symbol = symbolInput.value.trim().toUpperCase();
  const type = typeSelect.value;
  if (!symbol) return;

  const statusEl = $("#watchlist-status");
  statusEl.textContent = `Adding ${symbol}…`;
  statusEl.classList.remove("error");

  try {
    const res = await fetch("/api/watchlist", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symbol, name: symbol, type }),
    });
    const data = await res.json();
    if (!res.ok) {
      statusEl.textContent = data.error || "Failed to add ticker.";
      statusEl.classList.add("error");
      return;
    }
    symbolInput.value = "";
    loadWatchlist();
  } catch (err) {
    statusEl.textContent = "Failed to add ticker.";
    statusEl.classList.add("error");
  }
});

async function runScreen() {
  const btn = $("#run-screen-btn");
  const statusEl = $("#screen-status");
  btn.disabled = true;
  statusEl.classList.remove("error");
  statusEl.textContent = "Scanning universe… this respects free-tier API rate limits, so it can take up to a minute.";

  try {
    const res = await fetch("/api/screen");
    const data = await res.json();
    state.screen = data.results || [];
    renderGrid("screen-results", state.screen, { removable: false });
    const hits = state.screen.filter((a) => a.meetsThreshold).length;
    statusEl.textContent = `Scan complete — ${hits} candidate${hits === 1 ? "" : "s"} at 10%+ forecast upside. Updated ${relativeTime(data.generatedAt)}.`;
  } catch (err) {
    statusEl.textContent = "Scan failed. Check the server logs.";
    statusEl.classList.add("error");
  } finally {
    btn.disabled = false;
  }
}

$("#run-screen-btn").addEventListener("click", runScreen);

document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    $("#tab-" + btn.dataset.tab).classList.add("active");
  });
});

loadWatchlist();
