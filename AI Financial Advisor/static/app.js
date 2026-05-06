// =============================================
//   AI Financial Advisor — app.js
//   Handles: market data, portfolio analysis,
//   UI rendering, API calls to Flask backend
// =============================================

const BACKEND = "http://localhost:5000";

// ============= INIT =============
document.addEventListener("DOMContentLoaded", () => {
  updateClock();
  setInterval(updateClock, 1000);
  fetchMarketData();
  fetchTrending();
  setInterval(fetchMarketData, 30000); // refresh every 30s
});

// ============= CLOCK =============
function updateClock() {
  const el = document.getElementById("topTime");
  if (el) el.textContent = new Date().toLocaleTimeString("en-US", { hour12: false });
}

// ============= RISK SELECTOR =============
function setRisk(btn) {
  document.querySelectorAll(".risk-btn").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
  document.getElementById("riskLevel").value = btn.dataset.risk;
}

// ============= ADD / REMOVE ROWS =============
function addRow(type) {
  if (type === "stocks") {
    const div = document.createElement("div");
    div.className = "asset-row";
    div.innerHTML = `
      <input type="text" placeholder="Symbol (eg. AAPL)" class="inp inp-name"/>
      <input type="number" placeholder="Qty" class="inp inp-qty"/>
      <input type="number" placeholder="Buy Price ($)" class="inp inp-price"/>
      <button class="del-btn" onclick="removeRow(this)">&#10005;</button>`;
    document.getElementById("stockRows").appendChild(div);
  } else if (type === "crypto") {
    const div = document.createElement("div");
    div.className = "asset-row";
    div.innerHTML = `
      <input type="text" placeholder="Coin (eg. BTC)" class="inp inp-name"/>
      <input type="number" placeholder="Amount" class="inp inp-qty"/>
      <input type="number" placeholder="Buy Price ($)" class="inp inp-price"/>
      <button class="del-btn" onclick="removeRow(this)">&#10005;</button>`;
    document.getElementById("cryptoRows").appendChild(div);
  } else if (type === "sip") {
    const div = document.createElement("div");
    div.className = "sip-row";
    div.innerHTML = `
      <select class="inp inp-select">
        <option value="Equity">Equity Fund</option>
        <option value="Debt">Debt Fund</option>
        <option value="Hybrid">Hybrid Fund</option>
        <option value="ELSS">ELSS (Tax Saving)</option>
      </select>
      <input type="number" placeholder="Monthly ($)" class="inp inp-monthly"/>
      <input type="number" placeholder="Months" class="inp inp-months"/>
      <button class="del-btn" onclick="removeRow(this)">&#10005;</button>`;
    document.getElementById("sipRows").appendChild(div);
  }
}

function removeRow(btn) {
  btn.closest(".asset-row, .sip-row").remove();
}

// ============= COLLECT FORM DATA =============
function collectPortfolioData() {
  const stocks = [];
  document.querySelectorAll("#stockRows .asset-row").forEach(row => {
    const name     = row.querySelector(".inp-name")?.value.trim();
    const qty      = parseFloat(row.querySelector(".inp-qty")?.value);
    const buyPrice = parseFloat(row.querySelector(".inp-price")?.value);
    if (name && qty > 0 && buyPrice > 0) {
      stocks.push({ name, qty, buyPrice });
    }
  });

  const crypto = [];
  document.querySelectorAll("#cryptoRows .asset-row").forEach(row => {
    const coin     = row.querySelector(".inp-name")?.value.trim();
    const amount   = parseFloat(row.querySelector(".inp-qty")?.value);
    const buyPrice = parseFloat(row.querySelector(".inp-price")?.value);
    if (coin && amount > 0 && buyPrice > 0) {
      crypto.push({ coin, amount, buyPrice });
    }
  });

  const sip = [];
  document.querySelectorAll("#sipRows .sip-row").forEach(row => {
    const fundType = row.querySelector(".inp-select")?.value;
    const monthly  = parseFloat(row.querySelector(".inp-monthly")?.value);
    const months   = parseInt(row.querySelector(".inp-months")?.value);
    if (monthly > 0 && months > 0) {
      sip.push({ fundType, monthly, months });
    }
  });

  const riskLevel = document.getElementById("riskLevel").value;
  return { stocks, crypto, sip, riskLevel };
}

// ============= ANALYSE PORTFOLIO =============
async function analysePortfolio() {
  const data = collectPortfolioData();

  if (!data.stocks.length && !data.crypto.length && !data.sip.length) {
    alert("Please add at least one holding before analysing.");
    return;
  }

  // Show loading
  document.getElementById("welcomeState").style.display  = "none";
  document.getElementById("loadingState").style.display  = "flex";
  document.getElementById("resultsArea").style.display   = "none";

  const btn = document.getElementById("analyseBtn");
  btn.disabled = true;
  document.getElementById("analyseBtnText").textContent = "Analysing...";

  try {
    const resp = await fetch(`${BACKEND}/api/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data)
    });

    if (!resp.ok) {
      const err = await resp.json();
      throw new Error(err.error || `Server error ${resp.status}`);
    }

    const result = await resp.json();
    if (!result.success) throw new Error(result.error || "Analysis failed");

    renderResults(result);

  } catch (err) {
    document.getElementById("loadingState").style.display = "none";
    document.getElementById("welcomeState").style.display = "block";
    showError(err.message);
  } finally {
    btn.disabled = false;
    document.getElementById("analyseBtnText").textContent = "Analyse Portfolio";
  }
}

// ============= RENDER RESULTS =============
function renderResults(result) {
  document.getElementById("loadingState").style.display = "none";
  document.getElementById("resultsArea").style.display  = "flex";
  document.getElementById("resultsArea").style.flexDirection = "column";
  document.getElementById("resultsArea").style.gap = "16px";

  const s = result.summary;

  // --- Summary Cards ---
  const pnlSign = s.totalPnl >= 0 ? "+" : "";
  document.getElementById("summaryCards").innerHTML = `
    <div class="sum-card">
      <div class="sum-label">Total Invested</div>
      <div class="sum-value">$${fmt(s.totalInvested)}</div>
    </div>
    <div class="sum-card">
      <div class="sum-label">Current Value</div>
      <div class="sum-value">$${fmt(s.totalCurrent)}</div>
    </div>
    <div class="sum-card">
      <div class="sum-label">Total P&L</div>
      <div class="sum-value ${s.totalPnl >= 0 ? 'pos' : 'neg'}">${pnlSign}$${fmt(s.totalPnl)}</div>
      <div class="sum-sub ${s.totalPnlPct >= 0 ? 'sum-pos' : 'sum-neg'}">${pnlSign}${s.totalPnlPct.toFixed(2)}%</div>
    </div>
    <div class="sum-card">
      <div class="sum-label">Risk Level</div>
      <div class="sum-value" style="font-size:1rem;text-transform:capitalize">${s.riskLevel}</div>
      <div class="sum-sub" style="color:var(--text-muted)">Profile</div>
    </div>
  `;

  // --- Allocation Bars ---
  const alloc = s.allocation;
  document.getElementById("allocBars").innerHTML = `
    ${allocBar("Stocks",       alloc.stocks  || 0, "alloc-stock")}
    ${allocBar("Crypto",       alloc.crypto  || 0, "alloc-crypto")}
    ${allocBar("SIP / Funds",  alloc.sip     || 0, "alloc-sip")}
  `;

  // --- Overall Advice ---
  const advLines = (s.overallAdvice || []).map(line =>
    `<div class="advice-line"><div class="advice-dot"></div><div>${line}</div></div>`
  ).join("");
  document.getElementById("overallAdviceCard").innerHTML = `
    <div class="advice-header">Portfolio Recommendations</div>
    <div class="advice-lines">${advLines || "<div class='advice-line'><div class='advice-dot'></div><div>Your portfolio looks balanced. Keep monitoring.</div></div>"}</div>
  `;

  // --- Holdings Table ---
  const rows = result.items.map(item => {
    const pnlSign = item.pnl >= 0 ? "+" : "";
    const typeClass = item.type === "Stock" ? "type-stock" : item.type === "Crypto" ? "type-crypto" : "type-sip";
    const advClass  = getAdviceClass(item.advice);
    const qty       = item.type === "SIP" ? `$${fmt(item.monthly)}/mo` : item.qty;
    const buyP      = item.type === "SIP" ? `${item.months} months` : `$${fmt(item.buyPrice)}`;
    const curP      = item.type === "SIP" ? "—" : `$${fmt(item.currentPrice)}`;

    return `
      <tr>
        <td><span class="asset-name">${item.name}</span></td>
        <td><span class="asset-type-badge ${typeClass}">${item.type}</span></td>
        <td class="mono">${qty}</td>
        <td class="mono">${buyP}</td>
        <td class="mono">${curP}</td>
        <td class="mono">$${fmt(item.invested)}</td>
        <td class="mono">$${fmt(item.currentValue)}</td>
        <td class="mono ${item.pnl >= 0 ? 'pos' : 'neg'}">${pnlSign}$${fmt(item.pnl)}<br><span style="font-size:0.7rem">${pnlSign}${item.pnlPct.toFixed(1)}%</span></td>
        <td>
          <span class="advice-badge ${advClass}">${item.advice}</span>
          <div class="advice-reason">${item.reason}</div>
        </td>
      </tr>`;
  }).join("");

  document.getElementById("holdingsBody").innerHTML = rows;
}

// ============= HELPERS =============
function allocBar(label, pct, cls) {
  return `
    <div class="alloc-row">
      <div class="alloc-meta">
        <span class="alloc-asset">${label}</span>
        <span class="alloc-pct">${pct.toFixed(1)}%</span>
      </div>
      <div class="alloc-track">
        <div class="alloc-fill ${cls}" style="width:${pct}%"></div>
      </div>
    </div>`;
}

function getAdviceClass(advice) {
  const a = (advice || "").toLowerCase();
  if (a.includes("buy") || a.includes("dca") || a.includes("increase")) return "advice-buy";
  if (a.includes("sell"))   return "advice-sell";
  if (a.includes("hold") || a.includes("continue")) return "advice-hold";
  return "advice-review";
}

function fmt(n) {
  if (n === undefined || n === null) return "0";
  return Number(n).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

// ============= FETCH MARKET DATA =============
async function fetchMarketData() {
  try {
    const resp = await fetch(`${BACKEND}/api/market-data`);
    if (!resp.ok) throw new Error("Market data unavailable");
    const data = await resp.json();
    if (!data.success) throw new Error(data.error);

    renderLivePrices(data);
    renderTicker(data);
  } catch (err) {
    document.getElementById("livePrices").innerHTML =
      `<div style="color:var(--text-muted);font-size:0.8rem">Market data unavailable. Start the backend server.</div>`;
  }
}

function renderLivePrices(data) {
  const c = data.crypto || {};
  const idx = data.indices || {};
  const com = data.commodities || {};

  const rows = [
    { sym: "BTC",    val: c.bitcoin?.usd,          chg: c.bitcoin?.usd_24h_change },
    { sym: "ETH",    val: c.ethereum?.usd,          chg: c.ethereum?.usd_24h_change },
    { sym: "S&P 500",val: idx.sp500?.price,         chg: idx.sp500?.change },
    { sym: "NASDAQ", val: idx.nasdaq?.price,        chg: idx.nasdaq?.change },
    { sym: "Gold",   val: com.gold?.price,          chg: com.gold?.change },
    { sym: "Oil",    val: com.oil?.price,           chg: com.oil?.change },
  ];

  document.getElementById("livePrices").innerHTML = rows.map(r => {
    if (!r.val) return "";
    const chg = r.chg || 0;
    const chgStr = `${chg >= 0 ? "+" : ""}${Number(chg).toFixed(2)}%`;
    return `
      <div class="price-row">
        <span class="price-sym">${r.sym}</span>
        <span class="price-val">$${Number(r.val).toLocaleString("en-US", {maximumFractionDigits:2})}</span>
        <span class="price-chg ${chg >= 0 ? 'pos' : 'neg'}">${chgStr}</span>
      </div>`;
  }).join("");
}

function renderTicker(data) {
  const c   = data.crypto  || {};
  const idx = data.indices || {};
  const items = [
    { sym: "BTC",     val: c.bitcoin?.usd,    chg: c.bitcoin?.usd_24h_change },
    { sym: "ETH",     val: c.ethereum?.usd,   chg: c.ethereum?.usd_24h_change },
    { sym: "SOL",     val: c.solana?.usd,     chg: c.solana?.usd_24h_change },
    { sym: "S&P500",  val: idx.sp500?.price,  chg: idx.sp500?.change },
    { sym: "NASDAQ",  val: idx.nasdaq?.price, chg: idx.nasdaq?.change },
    { sym: "DOW",     val: idx.dow?.price,    chg: idx.dow?.change },
  ].filter(i => i.val);

  document.getElementById("tickerItems").innerHTML = items.map(i => {
    const chg = i.chg || 0;
    return `
      <div class="ticker-chip">
        <span class="ticker-sym">${i.sym}</span>
        <span class="ticker-val">$${Number(i.val).toLocaleString("en-US",{maximumFractionDigits:2})}</span>
        <span class="${chg >= 0 ? 'ticker-pos' : 'ticker-neg'}">${chg >= 0 ? "+" : ""}${Number(chg).toFixed(2)}%</span>
      </div>
      <span class="ticker-sep">|</span>`;
  }).join("");
}

// ============= FETCH TRENDING =============
async function fetchTrending() {
  try {
    const resp = await fetch(`${BACKEND}/api/trending`);
    if (!resp.ok) throw new Error();
    const data = await resp.json();
    if (!data.success) throw new Error();

    document.getElementById("trendingCrypto").innerHTML =
      data.trending_crypto.map((c, i) => `
        <div class="trend-item">
          <span class="trend-rank">#${i + 1}</span>
          ${c.thumb ? `<img src="${c.thumb}" class="trend-thumb" alt="${c.name}"/>` : ""}
          <span class="trend-name">${c.name}</span>
          <span class="trend-sym">${c.symbol}</span>
        </div>`).join("");
  } catch {
    document.getElementById("trendingCrypto").innerHTML =
      `<div style="color:var(--text-muted);font-size:0.8rem">Trending data unavailable.</div>`;
  }
}

// ============= ERROR DISPLAY =============
function showError(msg) {
  const existing = document.getElementById("errorBanner");
  if (existing) existing.remove();

  const div = document.createElement("div");
  div.id = "errorBanner";
  div.style.cssText = `
    background:#fef2f2; border:1px solid rgba(220,38,38,0.25);
    border-radius:8px; padding:14px 18px; margin:0 24px 16px;
    color:#dc2626; font-size:0.84rem; display:flex;
    justify-content:space-between; align-items:center; max-width:1440px;`;
  div.innerHTML = `
    <span><strong>Error:</strong> ${msg} — Make sure the Flask backend is running on port 5000.</span>
    <button onclick="this.parentElement.remove()" style="background:none;border:none;cursor:pointer;color:#dc2626;font-size:1rem;">&#10005;</button>`;
  document.querySelector(".page-layout").before(div);
}
