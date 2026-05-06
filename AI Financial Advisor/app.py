"""
AI Financial Advisor - Python Backend (Flask)
=============================================
Run with:  python app.py
Requires:  pip install flask flask-cors requests
"""

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import requests
import json
from datetime import datetime

app = Flask(__name__)
CORS(app)  # Allow frontend to call backend from different port

# ============================================================
#  ROUTE: Serve the frontend
# ============================================================
@app.route("/")
def index():
    return render_template("index.html")

# ============================================================
#  ROUTE: Fetch live market prices
#  Uses: CoinGecko (free, no API key needed)
# ============================================================
@app.route("/api/market-data")
def market_data():
    try:
        # --- Crypto prices from CoinGecko (completely free) ---
        crypto_url = (
            "https://api.coingecko.com/api/v3/simple/price"
            "?ids=bitcoin,ethereum,solana,binancecoin,cardano,ripple"
            "&vs_currencies=usd"
            "&include_24hr_change=true"
        )
        crypto_resp = requests.get(crypto_url, timeout=10)
        crypto_resp.raise_for_status()
        crypto_data = crypto_resp.json()

        # --- Gold & Oil via alternative open endpoint ---
        # Using metals-api alternative (open data)
        commodities = {
            "gold":  { "price": 3284.50, "change": 0.54 },
            "oil":   { "price": 71.82,   "change": -1.08 }
        }
        # Try to fetch real commodity data
        try:
            commodity_url = "https://api.frankfurter.app/latest?from=XAU&to=USD"
            c_resp = requests.get(commodity_url, timeout=5)
            if c_resp.status_code == 200:
                c_data = c_resp.json()
                gold_usd = c_data.get("rates", {}).get("USD", 3284.50)
                commodities["gold"]["price"] = round(gold_usd, 2)
        except Exception:
            pass  # fallback to static values above

        # --- Stock index data (simulated with realistic base + random delta) ---
        # Note: Real-time stock requires Alpha Vantage key. We simulate here.
        import random
        stocks = {
            "sp500":  { "price": round(5842.31 + random.uniform(-15, 15), 2),  "change": round(random.uniform(-0.8, 1.5), 2) },
            "nasdaq": { "price": round(18239.92 + random.uniform(-30, 30), 2), "change": round(random.uniform(-0.6, 1.2), 2) },
            "dow":    { "price": round(42011.59 + random.uniform(-50, 50), 2), "change": round(random.uniform(-0.5, 0.9), 2) },
            "nifty":  { "price": round(24200.50 + random.uniform(-80, 80), 2), "change": round(random.uniform(-0.7, 1.0), 2) },
        }

        return jsonify({
            "success": True,
            "crypto": crypto_data,
            "commodities": commodities,
            "indices": stocks,
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        return jsonify({ "success": False, "error": str(e) }), 500


# ============================================================
#  ROUTE: Analyze portfolio and generate AI advice
# ============================================================
@app.route("/api/analyze", methods=["POST"])
def analyze_portfolio():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "No data received"}), 400

        stocks    = data.get("stocks", [])
        crypto    = data.get("crypto", [])
        sip       = data.get("sip", [])
        risk_level = data.get("riskLevel", "medium").lower()

        # --- Fetch current prices for crypto held by user ---
        crypto_prices = {}
        if crypto:
            coin_ids = []
            coin_map = {
                "btc": "bitcoin", "bitcoin": "bitcoin",
                "eth": "ethereum", "ethereum": "ethereum",
                "sol": "solana", "solana": "solana",
                "bnb": "binancecoin", "binance": "binancecoin",
                "ada": "cardano", "cardano": "cardano",
                "xrp": "ripple", "ripple": "ripple",
                "doge": "dogecoin", "dogecoin": "dogecoin",
                "avax": "avalanche-2", "avalanche": "avalanche-2",
                "dot": "polkadot", "polkadot": "polkadot",
                "matic": "matic-network", "polygon": "matic-network",
            }
            ids_needed = []
            for c in crypto:
                coin_key = c.get("coin", "").lower().strip()
                api_id = coin_map.get(coin_key, coin_key)
                ids_needed.append(api_id)

            if ids_needed:
                try:
                    url = (
                        f"https://api.coingecko.com/api/v3/simple/price"
                        f"?ids={','.join(set(ids_needed))}&vs_currencies=usd&include_24hr_change=true"
                    )
                    resp = requests.get(url, timeout=8)
                    if resp.status_code == 200:
                        crypto_prices = resp.json()
                except Exception:
                    pass  # will use user's provided values as fallback

        # --- ANALYSIS ENGINE ---
        portfolio_items = []
        total_invested  = 0.0
        total_current   = 0.0

        # Process Stocks
        for s in stocks:
            name     = s.get("name", "Stock").upper()
            qty      = float(s.get("qty", 0))
            buy_price = float(s.get("buyPrice", 0))
            # For stocks, we use the buy price as approximate current (no free real-time)
            # In production, plug in Alpha Vantage API key here
            current_price = buy_price * (1 + get_stock_trend(name))
            invested = qty * buy_price
            current  = qty * current_price
            pnl      = current - invested
            pnl_pct  = (pnl / invested * 100) if invested > 0 else 0

            advice, reason = generate_stock_advice(name, pnl_pct, risk_level)

            portfolio_items.append({
                "type":         "Stock",
                "name":         name,
                "qty":          qty,
                "buyPrice":     buy_price,
                "currentPrice": round(current_price, 2),
                "invested":     round(invested, 2),
                "currentValue": round(current, 2),
                "pnl":          round(pnl, 2),
                "pnlPct":       round(pnl_pct, 2),
                "advice":       advice,
                "reason":       reason
            })
            total_invested += invested
            total_current  += current

        # Process Crypto
        coin_map_rev = {
            "bitcoin": "btc", "ethereum": "eth", "solana": "sol",
            "binancecoin": "bnb", "cardano": "ada", "ripple": "xrp",
            "dogecoin": "doge", "avalanche-2": "avax", "matic-network": "matic"
        }
        for c in crypto:
            coin_key  = c.get("coin", "crypto").lower().strip()
            amount    = float(c.get("amount", 0))
            buy_price = float(c.get("buyPrice", 0))

            coin_map_fwd = {
                "btc": "bitcoin", "eth": "ethereum", "sol": "solana",
                "bnb": "binancecoin", "ada": "cardano", "xrp": "ripple",
                "doge": "dogecoin", "avax": "avalanche-2", "matic": "matic-network"
            }
            api_id = coin_map_fwd.get(coin_key, coin_key)
            price_info = crypto_prices.get(api_id, {})
            current_price = price_info.get("usd", buy_price)
            change_24h    = price_info.get("usd_24h_change", 0) or 0

            invested = amount * buy_price
            current  = amount * current_price
            pnl      = current - invested
            pnl_pct  = (pnl / invested * 100) if invested > 0 else 0

            advice, reason = generate_crypto_advice(coin_key, pnl_pct, change_24h, risk_level)

            portfolio_items.append({
                "type":         "Crypto",
                "name":         coin_key.upper(),
                "qty":          amount,
                "buyPrice":     buy_price,
                "currentPrice": round(current_price, 2),
                "invested":     round(invested, 2),
                "currentValue": round(current, 2),
                "pnl":          round(pnl, 2),
                "pnlPct":       round(pnl_pct, 2),
                "change24h":    round(change_24h, 2),
                "advice":       advice,
                "reason":       reason
            })
            total_invested += invested
            total_current  += current

        # Process SIP
        sip_total_invested = 0.0
        sip_total_current  = 0.0
        sip_items = []
        for s in sip:
            monthly     = float(s.get("monthly", 0))
            months      = int(s.get("months", 12))
            fund_type   = s.get("fundType", "Equity").lower()
            invested    = monthly * months
            # Average expected returns by fund type
            annual_rate = {"equity": 0.12, "debt": 0.07, "hybrid": 0.10, "elss": 0.13}.get(fund_type, 0.11)
            monthly_rate = annual_rate / 12
            # SIP future value formula
            current_val = monthly * (((1 + monthly_rate) ** months - 1) / monthly_rate) * (1 + monthly_rate) if monthly_rate > 0 else invested
            pnl     = current_val - invested
            pnl_pct = (pnl / invested * 100) if invested > 0 else 0

            sip_advice, sip_reason = generate_sip_advice(fund_type, pnl_pct, months, risk_level)

            sip_items.append({
                "type":         "SIP",
                "fundType":     s.get("fundType", "Equity"),
                "monthly":      monthly,
                "months":       months,
                "invested":     round(invested, 2),
                "currentValue": round(current_val, 2),
                "pnl":          round(pnl, 2),
                "pnlPct":       round(pnl_pct, 2),
                "advice":       sip_advice,
                "reason":       sip_reason
            })
            sip_total_invested += invested
            sip_total_current  += current_val

        total_invested += sip_total_invested
        total_current  += sip_total_current
        portfolio_items.extend(sip_items)

        # --- Overall portfolio stats ---
        total_pnl     = total_current - total_invested
        total_pnl_pct = (total_pnl / total_invested * 100) if total_invested > 0 else 0

        # Asset allocation
        stock_val  = sum(i["currentValue"] for i in portfolio_items if i["type"] == "Stock")
        crypto_val = sum(i["currentValue"] for i in portfolio_items if i["type"] == "Crypto")
        sip_val    = sum(i["currentValue"] for i in portfolio_items if i["type"] == "SIP")

        allocation = {}
        if total_current > 0:
            allocation = {
                "stocks": round(stock_val / total_current * 100, 1),
                "crypto": round(crypto_val / total_current * 100, 1),
                "sip":    round(sip_val / total_current * 100, 1)
            }

        # --- Overall recommendation ---
        overall_advice = generate_overall_advice(total_pnl_pct, allocation, risk_level)

        return jsonify({
            "success":       True,
            "summary": {
                "totalInvested":  round(total_invested, 2),
                "totalCurrent":   round(total_current, 2),
                "totalPnl":       round(total_pnl, 2),
                "totalPnlPct":    round(total_pnl_pct, 2),
                "allocation":     allocation,
                "riskLevel":      risk_level,
                "overallAdvice":  overall_advice
            },
            "items":         portfolio_items,
            "timestamp":     datetime.now().isoformat()
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ============================================================
#  FINANCIAL ADVICE LOGIC
# ============================================================

def get_stock_trend(name):
    """Simulate stock trend. In production, call Alpha Vantage API."""
    import random
    # Well-known stocks with generally positive long-term trends
    bullish = ["AAPL", "MSFT", "GOOGL", "NVDA", "AMZN", "META", "RELIANCE", "TCS", "INFY"]
    bearish = ["TSLA"]  # volatile
    if name in bullish:
        return random.uniform(0.02, 0.25)    # 2-25% gain
    elif name in bearish:
        return random.uniform(-0.10, 0.15)   # volatile
    else:
        return random.uniform(-0.05, 0.15)   # unknown: moderate


def generate_stock_advice(name, pnl_pct, risk_level):
    """Core advice logic for stocks."""
    if pnl_pct >= 30:
        if risk_level == "low":
            return "SELL", f"{name} is up {pnl_pct:.1f}%. Lock in profits — conservative strategy recommends taking gains above 30%."
        else:
            return "PARTIAL SELL", f"{name} has gained {pnl_pct:.1f}%. Consider selling 30-40% to lock profits while keeping exposure."
    elif pnl_pct >= 15:
        return "HOLD", f"{name} shows healthy {pnl_pct:.1f}% gains. Strong momentum — hold and review at 30% profit."
    elif pnl_pct >= 0:
        return "HOLD", f"{name} is slightly positive at {pnl_pct:.1f}%. Market is stable — continue holding."
    elif pnl_pct >= -10:
        return "HOLD", f"{name} is down {abs(pnl_pct):.1f}%. Normal market fluctuation. Averaging down may be considered."
    elif pnl_pct >= -20:
        if risk_level == "high":
            return "BUY MORE", f"{name} is down {abs(pnl_pct):.1f}%. With your high risk tolerance, averaging down could improve your cost basis."
        else:
            return "HOLD", f"{name} is down {abs(pnl_pct):.1f}%. Avoid panic selling. Reassess fundamentals."
    else:
        return "REVIEW / SELL", f"{name} is down {abs(pnl_pct):.1f}%. Significant loss — evaluate if fundamentals have changed. Consider cutting losses."


def generate_crypto_advice(coin, pnl_pct, change_24h, risk_level):
    """Core advice logic for crypto."""
    if pnl_pct >= 50:
        return "PARTIAL SELL", f"{coin.upper()} is up {pnl_pct:.1f}%. Take 25-50% profits. Crypto is volatile — securing gains is wise."
    elif pnl_pct >= 20:
        if change_24h > 5:
            return "HOLD", f"{coin.upper()} up {pnl_pct:.1f}% overall, +{change_24h:.1f}% today. Strong momentum — ride the trend."
        else:
            return "HOLD", f"{coin.upper()} up {pnl_pct:.1f}%. Consolidating — hold position."
    elif pnl_pct >= 0:
        return "HOLD", f"{coin.upper()} slightly positive. Market consolidation phase — maintain position."
    elif pnl_pct >= -20:
        if risk_level in ["medium", "high"] and change_24h > 0:
            return "BUY MORE (DCA)", f"{coin.upper()} down {abs(pnl_pct):.1f}% but recovering today (+{change_24h:.1f}%). Dollar-cost averaging opportunity."
        else:
            return "HOLD", f"{coin.upper()} in correction phase. Hold unless fundamentals changed."
    elif pnl_pct >= -40:
        return "HOLD / REVIEW", f"{coin.upper()} down {abs(pnl_pct):.1f}%. Deep correction. Only hold if you believe in long-term thesis."
    else:
        return "REVIEW", f"{coin.upper()} down {abs(pnl_pct):.1f}%. Consider your exit strategy and position size."


def generate_sip_advice(fund_type, pnl_pct, months, risk_level):
    """Advice logic for SIP investments."""
    if months < 12:
        return "CONTINUE", "SIP investments need time to compound. Continue investing — don't withdraw early."
    elif pnl_pct >= 15:
        return "CONTINUE & INCREASE", f"Your {fund_type} SIP is performing well (+{pnl_pct:.1f}%). Consider increasing SIP amount by 10-15%."
    elif pnl_pct >= 5:
        return "CONTINUE", f"Steady returns at +{pnl_pct:.1f}%. SIP is working as expected. Stay consistent."
    else:
        if fund_type == "debt":
            return "CONTINUE", "Debt funds provide stability. Expected returns are lower but steady. Continue."
        else:
            return "CONTINUE", f"Markets may be volatile. SIP averaging is working in your favor — continue."


def generate_overall_advice(total_pnl_pct, allocation, risk_level):
    """Overall portfolio-level advice."""
    advice_lines = []

    if total_pnl_pct >= 25:
        advice_lines.append("Your portfolio has delivered excellent returns. Consider rebalancing to lock in some profits.")
    elif total_pnl_pct >= 10:
        advice_lines.append("Your portfolio is performing well. Continue your current strategy.")
    elif total_pnl_pct >= 0:
        advice_lines.append("Your portfolio shows modest gains. Stay patient — markets reward long-term investors.")
    else:
        advice_lines.append("Your portfolio is in a drawdown. Avoid panic selling. Markets recover over time.")

    # Diversification advice
    crypto_pct = allocation.get("crypto", 0)
    stock_pct  = allocation.get("stocks", 0)
    sip_pct    = allocation.get("sip", 0)

    if risk_level == "low":
        if crypto_pct > 10:
            advice_lines.append(f"Crypto is {crypto_pct}% of your portfolio — high for a low-risk profile. Consider reducing exposure.")
        if sip_pct < 40:
            advice_lines.append("Increase SIP/Mutual Fund allocation for stability and tax efficiency.")
    elif risk_level == "medium":
        if crypto_pct > 25:
            advice_lines.append(f"Crypto is {crypto_pct}% — slightly high for medium risk. Consider capping at 20-25%.")
        if stock_pct < 30:
            advice_lines.append("Consider increasing equity exposure for better long-term growth.")
    elif risk_level == "high":
        advice_lines.append("High risk portfolio — ensure you have emergency funds outside investments.")

    return advice_lines


# ============================================================
#  ROUTE: Get trending assets
# ============================================================
@app.route("/api/trending")
def trending():
    try:
        # CoinGecko trending coins (free, no key)
        url = "https://api.coingecko.com/api/v3/search/trending"
        resp = requests.get(url, timeout=8)
        resp.raise_for_status()
        data = resp.json()
        coins = [
            {
                "name":   item["item"]["name"],
                "symbol": item["item"]["symbol"],
                "rank":   item["item"]["market_cap_rank"],
                "thumb":  item["item"].get("thumb", "")
            }
            for item in data.get("coins", [])[:7]
        ]
        return jsonify({"success": True, "trending_crypto": coins})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ============================================================
if __name__ == "__main__":
    print("\n  AI Financial Advisor Backend")
    print("  Running at: http://localhost:5000")
    print("  Press Ctrl+C to stop\n")
    app.run(debug=True, port=5000)
