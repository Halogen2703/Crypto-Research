import requests
import streamlit as st

st.set_page_config(page_title="Crypto Research App", page_icon="📊", layout="centered")

COINGECKO_BASE = "https://api.coingecko.com/api/v3"
DEFILLAMA_PROTOCOLS = "https://api.llama.fi/protocols"
HEADERS = {"User-Agent": "Mozilla/5.0"}

st.title("📊 Crypto Research & Airdrop App")
st.caption("Powered by CoinGecko & DefiLlama (Free Tier) — Not financial advice")


@st.cache_data(ttl=600)
def fetch_json(url, params=None):
    resp = requests.get(url, params=params, headers=HEADERS, timeout=20)
    if resp.status_code == 429:
        raise RuntimeError("CoinGecko rate limit hit (too many quick searches). Wait 60 seconds and try again.")
    resp.raise_for_status()
    return resp.json()


tab1, tab2 = st.tabs(["🔍 Coin Analyzer", "🎁 Airdrop Watchlist"])

with tab1:
    coin_query = st.text_input(
        "Enter coin name, ticker, or CoinGecko ID (e.g., bitcoin, solana, arbitrum):",
        "solana",
    ).strip().lower()
    analyze_btn = st.button("Analyze Coin", type="primary", use_container_width=True)

    if analyze_btn and coin_query:
        with st.spinner(f"Fetching live data for '{coin_query}'..."):
            try:
                # 1. Search CoinGecko
                search_res = fetch_json(f"{COINGECKO_BASE}/search", params={"query": coin_query})
                coins = search_res.get("coins", [])
                if not coins:
                    st.error("Coin not found. Try the full name (e.g., 'ethereum' instead of 'eth').")
                    st.stop()

                # Prefer exact ID or exact symbol match, otherwise top result
                match = next(
                    (c for c in coins if c.get("id", "").lower() == coin_query or c.get("symbol", "").lower() == coin_query),
                    coins[0],
                )
                coin_id = match["id"]

                # 2. Fetch full coin details safely
                data = fetch_json(
                    f"{COINGECKO_BASE}/coins/{coin_id}",
                    params={
                        "localization": "false",
                        "tickers": "false",
                        "market_data": "true",
                        "community_data": "true",
                        "developer_data": "true",
                        "sparkline": "false",
                    },
                )

                m = data.get("market_data") or {}
                price = (m.get("current_price") or {}).get("usd") or 0
                mcap = (m.get("market_cap") or {}).get("usd") or 0
                fdv = (m.get("fully_diluted_valuation") or {}).get("usd") or 0
                circ = m.get("circulating_supply") or 0
                total = m.get("total_supply") or m.get("max_supply") or 0
                ath = (m.get("ath") or {}).get("usd") or 0
                ath_chg = (m.get("ath_change_percentage") or {}).get("usd") or 0
                vol_24h = (m.get("total_volume") or {}).get("usd") or 0

                circ_ratio = (circ / total * 100) if total > 0 else None
                fdv_mcap = (fdv / mcap) if mcap > 0 and fdv > 0 else None

                # 3. Fetch 365-day history safely
                prices = []
                yr_chg = 0
                try:
                    chart = fetch_json(
                        f"{COINGECKO_BASE}/coins/{coin_id}/market_chart",
                        params={"vs_currency": "usd", "days": "365"},
                    )
                    prices = [p[1] for p in chart.get("prices", [])]
                    if len(prices) > 1 and prices[0] > 0:
                        yr_chg = (prices[-1] - prices[0]) / prices[0] * 100
                except Exception:
                    st.warning("365-day chart data is unavailable for this token right now.")

                # Header & Metrics
                st.subheader(f"{data.get('name', coin_id)} ({data.get('symbol', '').upper()}) · Rank #{data.get('market_cap_rank') or 'N/A'}")
                c1, c2 = st.columns(2)
                c1.metric("Current Price", f"${price:,.6f}" if price < 0.01 else f"${price:,.4f}", f"{yr_chg:+.1f}% (1Y)")
                c2.metric("All-Time High", f"${ath:,.6f}" if ath < 0.01 else f"${ath:,.4f}", f"{ath_chg:.1f}% from ATH")

                c3, c4 = st.columns(2)
                c3.metric("Market Cap", f"${mcap:,.0f}" if mcap else "N/A")
                c4.metric("FDV (Full Supply)", f"${fdv:,.0f}" if fdv else "N/A")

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
                if price > 0:
                    dilution = (circ / total) if (total > 0 and circ > 0) else 1.0
                    for label, mult in [("Bear (0.5x MCap)", 0.5), ("Base (2.5x MCap)", 2.5), ("Bull (6.0x MCap)", 6.0)]:
                        target = price * mult * dilution
                        pct = (target - price) / price * 100
                        st.write(f"**{label}:** `${target:,.6f}` ({pct:+.1f}%)" if target < 0.01 else f"**{label}:** `${target:,.4f}` ({pct:+.1f}%)")
                    st.caption("Assumes full supply dilution. Mathematical illustration only—not a guaranteed prediction.")
                else:
                    st.info("Price data unavailable for 3-year scenario math.")

            except Exception as e:
                st.error(f"Could not load '{coin_query}': {e}")

with tab2:
    st.markdown("### Potential Airdrop Watchlist (Tokenless Protocols)")
    st.caption("Live protocols on DefiLlama with real TVL ($20M+) and no listed token yet.")
    if st.button("Scan DefiLlama Airdrops", use_container_width=True):
        with st.spinner("Scanning DefiLlama..."):
            try:
                protocols = fetch_json(DEFILLAMA_PROTOCOLS)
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
