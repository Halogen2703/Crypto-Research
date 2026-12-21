import requests
import streamlit as st

st.set_page_config(page_title="Crypto Research App", page_icon="📊", layout="centered")

COINGECKO_BASE = "https://api.coingecko.com/api/v3"
DEFILLAMA_PROTOCOLS = "https://api.llama.fi/protocols"

st.title("📊 Crypto Research & Airdrop App")
st.caption("Powered by CoinGecko & DefiLlama (Free Tier) — Not financial advice")

tab1, tab2 = st.tabs(["🔍 Coin Analyzer", "🎁 Airdrop Watchlist"])

with tab1:
    coin_query = st.text_input("Enter coin name or CoinGecko ID (e.g., bitcoin, solana, arbitrum):", "solana").strip().lower()
    analyze_btn = st.button("Analyze Coin", type="primary", use_container_width=True)

    if analyze_btn and coin_query:
        with st.spinner(f"Fetching live data for '{coin_query}'..."):
            try:
                # 1. Search for the exact CoinGecko ID
                search_res = requests.get(f"{COINGECKO_BASE}/search", params={"query": coin_query}, timeout=15).json()
                coins = search_res.get("coins", [])
                if not coins:
                    st.error("Coin not found. Try a different name or symbol.")
                    st.stop()
                coin_id = coins[0]["id"]

                # 2. Fetch full coin details
                data = requests.get(
                    f"{COINGECKO_BASE}/coins/{coin_id}",
                    params={
                        "localization": "false",
                        "tickers": "false",
                        "market_data": "true",
                        "community_data": "true",
                        "developer_data": "true",
                        "sparkline": "false",
                    },
                    timeout=15,
                ).json()

                m = data["market_data"]
                price = m["current_price"].get("usd", 0) or 0
                mcap = m["market_cap"].get("usd", 0) or 0
                fdv = m["fully_diluted_valuation"].get("usd", 0) or 0
                circ = m.get("circulating_supply") or 0
                total = m.get("total_supply") or m.get("max_supply") or 0
                ath = m["ath"].get("usd", 0) or 0
                ath_chg = m["ath_change_percentage"].get("usd", 0) or 0
                vol_24h = m["total_volume"].get("usd", 0) or 0

                circ_ratio = (circ / total * 100) if total > 0 else None
                fdv_mcap = (fdv / mcap) if mcap > 0 and fdv > 0 else None

                # 3. Fetch 365-day history
                chart = requests.get(
                    f"{COINGECKO_BASE}/coins/{coin_id}/market_chart",
                    params={"vs_currency": "usd", "days": "365"},
                    timeout=15,
                ).json()
                prices = [p[1] for p in chart.get("prices", [])]
                yr_chg = ((prices[-1] - prices[0]) / prices[0] * 100) if len(prices) > 1 and prices[0] > 0 else 0

                # Header & Metrics
                st.subheader(f"{data['name']} ({data['symbol'].upper()}) · Rank #{data.get('market_cap_rank', 'N/A')}")
                c1, c2 = st.columns(2)
                c1.metric("Current Price", f"${price:,.4f}", f"{yr_chg:+.1f}% (1Y)")
                c2.metric("All-Time High", f"${ath:,.4f}", f"{ath_chg:.1f}% from ATH")

                c3, c4 = st.columns(2)
                c3.metric("Market Cap", f"${mcap:,.0f}")
                c4.metric("FDV (Full Supply)", f"${fdv:,.0f}")

                if prices:
                    st.line_chart(prices, height=180)

                # Due-Diligence Flags
                st.markdown("### Tokenomics & Safety Checks")
                flags = []
                if circ_ratio is not None and circ_ratio < 40:
                    flags.append(f"⚠️ Low circulating supply ({circ_ratio:.1f}%) — check token unlock schedules.")
                if fdv_mcap is not None and fdv_mcap > 2.5:
                    flags.append(f"⚠️ High FDV/MCap ({fdv_mcap:.2f}x) — risk of future sell pressure.")
                if mcap > 0 and (vol_24h / mcap) < 0.01:
                    flags.append("⚠️ Low liquidity (24h volume < 1% of market cap).")
                if not flags:
                    flags.append("✅ No major supply/liquidity red flags detected on CoinGecko. Still verify team & GitHub.")
                for f in flags:
                    st.write(f)

                # 3-Year Illustrative Return Scenarios
                st.markdown("### Illustrative 3-Year Price Scenarios")
                dilution = (circ / total) if (total > 0 and circ > 0) else 1.0
                for label, mult in [("Bear (0.5x MCap)", 0.5), ("Base (2.5x MCap)", 2.5), ("Bull (6.0x MCap)", 6.0)]:
                    target = price * mult * dilution
                    pct = ((target - price) / price * 100) if price > 0 else 0
                    st.write(f"**{label}:** `${target:,.4f}` ({pct:+.1f}%)")
                st.caption("Assumes full supply dilution. Mathematical illustration only—not a guaranteed prediction.")

            except Exception as e:
                st.error(f"Error fetching data: {e}")

with tab2:
    st.markdown("### Potential Airdrop Watchlist (Tokenless Protocols)")
    st.caption("Live protocols on DefiLlama with real TVL ($20M+) and no listed token yet.")
    if st.button("Scan DefiLlama Airdrops", use_container_width=True):
        with st.spinner("Scanning DefiLlama..."):
            try:
                protocols = requests.get(DEFILLAMA_PROTOCOLS, timeout=20).json()
                candidates = [
                    p for p in protocols
                    if (p.get("tvl") or 0) >= 20_000_000 and (p.get("symbol") or "").strip() in ("", "-", None)
                ]
                candidates.sort(key=lambda x: x.get("tvl", 0), reverse=True)
                for i, p in enumerate(candidates[:15], 1):
                    chains = ", ".join(p.get("chains", [])[:3])
                    st.write(f"**{i}. {p['name']}** — {p.get('category', 'N/A')} | TVL: **${p.get('tvl', 0):,.0f}** | Chains: {chains}")
                st.info("Safety rule: Never pay to claim an airdrop or share your seed phrase. Always verify on official channels.")
            except Exception as e:
                st.error(f"Error scanning DefiLlama: {e}")
