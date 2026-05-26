import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import requests
import json
import os
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

st.set_page_config(
    page_title="Crypto Tracker",
    page_icon="💰",
    layout="wide"
)

st.title("💰 Crypto Portfolio Tracker")
st.markdown("Track real-time crypto prices, "
            "manage your portfolio and "
            "analyze performance.")
st.markdown("---")

# Fetch crypto prices from CoinGecko
@st.cache_data(ttl=300)
def get_crypto_prices():
    url = (
        "https://api.coingecko.com/api/v3/"
        "coins/markets"
        "?vs_currency=inr"
        "&order=market_cap_desc"
        "&per_page=50"
        "&page=1"
        "&sparkline=false"
        "&price_change_percentage=1h,24h,7d"
    )
    try:
        response = requests.get(
            url, timeout=10)
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return None

@st.cache_data(ttl=300)
def get_coin_history(coin_id, days=30):
    url = (
        f"https://api.coingecko.com/api/v3/"
        f"coins/{coin_id}/market_chart"
        f"?vs_currency=inr&days={days}"
    )
    try:
        response = requests.get(
            url, timeout=10)
        if response.status_code == 200:
            data   = response.json()
            prices = data.get('prices', [])
            df     = pd.DataFrame(
                prices,
                columns=['timestamp', 'price'])
            df['date'] = pd.to_datetime(
                df['timestamp'], unit='ms')
            return df
    except:
        pass
    return None

# Fallback static prices if API unavailable
FALLBACK_PRICES = {
    'bitcoin':   {'name': 'Bitcoin',  'symbol': 'BTC', 'price': 5800000, 'change_24h': 2.3},
    'ethereum':  {'name': 'Ethereum', 'symbol': 'ETH', 'price': 310000,  'change_24h': 1.8},
    'binancecoin':{'name': 'BNB',     'symbol': 'BNB', 'price': 48000,   'change_24h': -0.5},
    'solana':    {'name': 'Solana',   'symbol': 'SOL', 'price': 13000,   'change_24h': 3.2},
    'cardano':   {'name': 'Cardano',  'symbol': 'ADA', 'price': 38,      'change_24h': -1.1},
    'ripple':    {'name': 'XRP',      'symbol': 'XRP', 'price': 45,      'change_24h': 0.8},
    'dogecoin':  {'name': 'Dogecoin', 'symbol': 'DOGE','price': 12,      'change_24h': 1.5},
    'polkadot':  {'name': 'Polkadot', 'symbol': 'DOT', 'price': 550,     'change_24h': -2.1},
}

# Session state for portfolio
if 'portfolio' not in st.session_state:
    st.session_state.portfolio = {
        'Bitcoin':   {'symbol': 'BTC', 'id': 'bitcoin',    'qty': 0.05,  'avg_buy': 4500000},
        'Ethereum':  {'symbol': 'ETH', 'id': 'ethereum',   'qty': 0.5,   'avg_buy': 250000},
        'Solana':    {'symbol': 'SOL', 'id': 'solana',     'qty': 5.0,   'avg_buy': 10000},
        'Dogecoin':  {'symbol': 'DOGE','id': 'dogecoin',   'qty': 1000,  'avg_buy': 10},
    }

# Sidebar — Add to portfolio
st.sidebar.header("💼 My Portfolio")
st.sidebar.markdown("### ➕ Add Coin")

coin_options = [
    'bitcoin', 'ethereum', 'binancecoin',
    'solana', 'cardano', 'ripple',
    'dogecoin', 'polkadot', 'avalanche-2',
    'chainlink', 'polygon', 'litecoin'
]
coin_names = {
    'bitcoin': 'Bitcoin', 'ethereum': 'Ethereum',
    'binancecoin': 'BNB', 'solana': 'Solana',
    'cardano': 'Cardano', 'ripple': 'XRP',
    'dogecoin': 'Dogecoin', 'polkadot': 'Polkadot',
    'avalanche-2': 'Avalanche', 'chainlink': 'Chainlink',
    'polygon': 'Polygon', 'litecoin': 'Litecoin'
}

selected_coin = st.sidebar.selectbox(
    "Coin:", coin_options,
    format_func=lambda x: coin_names.get(x, x))
qty_input = st.sidebar.number_input(
    "Quantity:", min_value=0.0,
    value=0.1, step=0.01,
    format="%.4f")
buy_price = st.sidebar.number_input(
    "Avg Buy Price (₹):",
    min_value=0.0, value=100000.0,
    step=1000.0)

if st.sidebar.button("➕ Add to Portfolio",
                     type="primary"):
    name = coin_names.get(
        selected_coin, selected_coin)
    st.session_state.portfolio[name] = {
        'symbol': selected_coin[:4].upper(),
        'id':     selected_coin,
        'qty':    qty_input,
        'avg_buy':buy_price
    }
    st.sidebar.success(
        f"✅ {name} added!")
    st.rerun()

# Remove coin
if st.session_state.portfolio:
    remove_coin = st.sidebar.selectbox(
        "Remove coin:",
        ['None'] + list(
            st.session_state.portfolio.keys())
    )
    if st.sidebar.button("🗑️ Remove"):
        if remove_coin != 'None':
            del st.session_state\
                .portfolio[remove_coin]
            st.rerun()

# Fetch prices
with st.spinner("Fetching live prices..."):
    market_data = get_crypto_prices()

# Build price lookup
price_lookup = {}
if market_data:
    for coin in market_data:
        price_lookup[coin['id']] = {
            'price':     coin['current_price'],
            'change_24h': coin.get(
               'price_change_percentage_24h'
            ) or 0,
            'change_7d': coin.get(
                'price_change_percentage_7d_in_currency'
            ) or 0,
            'market_cap':coin.get('market_cap', 0),
            'volume':    coin.get(
                'total_volume', 0),
            'name':      coin['name'],
            'symbol':    coin['symbol'].upper(),
            'image':     coin.get('image', '')
        }
    st.success(
        "✅ Live prices loaded from CoinGecko!")
else:
    for cid, data in FALLBACK_PRICES.items():
        price_lookup[cid] = {
            'price':      data['price'],
            'change_24h': data['change_24h'],
            'change_7d':  0,
            'market_cap': 0,
            'volume':     0,
            'name':       data['name'],
            'symbol':     data['symbol'],
            'image':      ''
        }
    st.warning(
        "⚠️ Using offline prices — "
        "connect to internet for live data")

# Tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "💼 Portfolio",
    "📊 Market",
    "📈 Charts",
    "🧮 Calculator"
])

# Tab 1 — Portfolio
with tab1:
    st.markdown("### 💼 Portfolio Overview")

    portfolio = st.session_state.portfolio
    port_rows = []

    for name, holding in portfolio.items():
        coin_id    = holding['id']
        qty        = holding['qty']
        avg_buy    = holding['avg_buy']
        curr_price = price_lookup.get(
            coin_id, {}).get('price', avg_buy)
        change_24h = price_lookup.get(
            coin_id, {}).get('change_24h', 0)

        curr_value = curr_price * qty
        buy_value  = avg_buy * qty
        pnl        = curr_value - buy_value
        pnl_pct    = ((curr_value - buy_value)
                      / buy_value * 100) \
            if buy_value > 0 else 0

        port_rows.append({
            'Coin':          name,
            'Symbol':        holding['symbol'],
            'Qty':           qty,
            'Avg Buy (₹)':   f"₹{avg_buy:,.0f}",
            'Current (₹)':   f"₹{curr_price:,.0f}",
            '24h %':         f"{change_24h:+.2f}%",
            'Value (₹)':     curr_value,
            'P&L (₹)':       pnl,
            'P&L %':         f"{pnl_pct:+.2f}%"
        })

    if port_rows:
        total_value = sum(
            r['Value (₹)'] for r in port_rows)
        total_cost  = sum(
            portfolio[r['Coin']]['avg_buy'] *
            portfolio[r['Coin']]['qty']
            for r in port_rows
        )
        total_pnl   = total_value - total_cost
        total_pnl_pct = (
            total_pnl / total_cost * 100
        ) if total_cost > 0 else 0

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Portfolio Value",
                  f"₹{total_value:,.0f}")
        c2.metric("Total Invested",
                  f"₹{total_cost:,.0f}")
        c3.metric("Total P&L",
                  f"₹{total_pnl:,.0f}",
                  f"{total_pnl_pct:+.2f}%")
        c4.metric("Coins Held",
                  len(port_rows))

        st.markdown("---")

        # Portfolio table
        df_port = pd.DataFrame(port_rows)
        display = df_port[[
            'Coin', 'Symbol', 'Qty',
            'Avg Buy (₹)', 'Current (₹)',
            '24h %', 'P&L %'
        ]]

        def color_pnl(val):
            color = 'green' \
                if '+' in str(val) \
                else 'red' \
                if '-' in str(val) \
                else 'black'
            return f'color: {color}'

        st.dataframe(
            display.style.applymap(
                color_pnl,
                subset=['24h %', 'P&L %']),
            use_container_width=True,
            hide_index=True)

        # Portfolio allocation pie
        col1, col2 = st.columns(2)
        with col1:
            fig = px.pie(
                values=[r['Value (₹)']
                        for r in port_rows],
                names=[r['Coin']
                       for r in port_rows],
                title='Portfolio Allocation',
                color_discrete_sequence=
                    px.colors.qualitative.Set2
            )
            fig.update_layout(height=350)
            st.plotly_chart(
                fig,
                use_container_width=True)

        with col2:
            # P&L bar
            pnl_vals = [r['P&L (₹)']
                        for r in port_rows]
            pnl_names = [r['Coin']
                         for r in port_rows]
            colors_pnl = [
                '#2ecc71' if v >= 0
                else '#e74c3c'
                for v in pnl_vals
            ]
            fig2 = go.Figure(go.Bar(
                x=pnl_names,
                y=pnl_vals,
                marker_color=colors_pnl,
                marker_line_color='black',
                marker_line_width=1
            ))
            fig2.add_hline(
                y=0, line_dash="dash",
                line_color="black")
            fig2.update_layout(
                title='P&L by Coin (₹)',
                yaxis_title='P&L (₹)',
                height=350,
                template='plotly_white'
            )
            st.plotly_chart(
                fig2,
                use_container_width=True)

# Tab 2 — Market
with tab2:
    st.markdown("### 📊 Market Overview")

    if price_lookup:
        market_rows = []
        for cid, data in list(price_lookup.items())[:20]:
            change_24h = data.get('change_24h') or 0
            change_7d = data.get('change_7d') or 0

            market_rows.append({
             'Coin': data['name'],
            'Symbol': data['symbol'],
            'Price (₹)': f"₹{data['price']:,.2f}",
            '24h %': f"{change_24h:+.2f}%",
            '7d %': f"{change_7d:+.2f}%",
            'Market Cap': (
               f"₹{data['market_cap']/1e9:.1f}B"
               if data['market_cap'] > 0
               else 'N/A'
        )
    })


        mkt_df = pd.DataFrame(market_rows)

        def highlight_change(val):
            if isinstance(val, str) and '%' in val:
                color = 'green' \
                    if '+' in val \
                    else 'red' \
                    if val.startswith('-') \
                    else 'black'
                return f'color: {color}'
            return ''

        st.dataframe(
            mkt_df.style.applymap(
                highlight_change,
                subset=['24h %', '7d %']),
            use_container_width=True,
            hide_index=True)

        # Top gainers vs losers
        numeric_data = [
            {'name': d['name'],
             'change': d['change_24h']}
            for d in price_lookup.values()
            if d['change_24h'] is not None
        ]
        numeric_data.sort(
            key=lambda x: x['change'],
            reverse=True)

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### 🚀 Top Gainers")
            for item in numeric_data[:5]:
                st.metric(
                    item['name'],
                    f"{item['change']:+.2f}%")

        with col2:
            st.markdown("#### 📉 Top Losers")
            for item in numeric_data[-5:][::-1]:
                st.metric(
                    item['name'],
                    f"{item['change']:+.2f}%")

# Tab 3 — Charts
with tab3:
    st.markdown("### 📈 Price Charts")

    chart_coin = st.selectbox(
        "Select coin:",
        list(coin_names.keys()),
        format_func=lambda x:
            coin_names.get(x, x)
    )
    days = st.selectbox(
        "Time period:",
        [7, 14, 30, 90, 180],
        index=2,
        format_func=lambda x: f"{x} days"
    )

    if st.button("📈 Load Chart",
                 type="primary"):
        with st.spinner("Loading chart data..."):
            hist = get_coin_history(
                chart_coin, days)

        if hist is not None:
            fig3 = go.Figure()
            fig3.add_trace(go.Scatter(
                x=hist['date'],
                y=hist['price'],
                mode='lines',
                name=coin_names.get(
                    chart_coin, chart_coin),
                line=dict(color='#f39c12',
                          width=2),
                fill='tozeroy',
                fillcolor='rgba(243,156,18,0.1)'
            ))

            # Add moving averages
            if len(hist) >= 7:
                hist['MA7'] = hist['price']\
                    .rolling(7).mean()
                fig3.add_trace(go.Scatter(
                    x=hist['date'],
                    y=hist['MA7'],
                    mode='lines',
                    name='7-Day MA',
                    line=dict(
                        color='#e74c3c',
                        width=1.5,
                        dash='dash')
                ))

            fig3.update_layout(
                title=f"{coin_names.get(chart_coin, chart_coin)} "
                      f"— {days} Day Price (₹)",
                xaxis_title='Date',
                yaxis_title='Price (₹)',
                height=450,
                template='plotly_white'
            )
            st.plotly_chart(
                fig3,
                use_container_width=True)

            # Price stats
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Current",
                      f"₹{hist['price'].iloc[-1]:,.0f}")
            c2.metric("High",
                      f"₹{hist['price'].max():,.0f}")
            c3.metric("Low",
                      f"₹{hist['price'].min():,.0f}")
            change = (
                (hist['price'].iloc[-1] -
                 hist['price'].iloc[0]) /
                hist['price'].iloc[0] * 100
            )
            c4.metric(f"{days}d Change",
                      f"{change:+.2f}%")
        else:
            st.warning(
                "Could not load chart data. "
                "Check your connection.")

# Tab 4 — Calculator
with tab4:
    st.markdown("### 🧮 Crypto Calculator")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 💰 Investment Calculator")
        invest_coin = st.selectbox(
            "Coin:",
            list(coin_names.keys()),
            format_func=lambda x:
                coin_names.get(x, x),
            key="calc_coin"
        )
        invest_amt = st.number_input(
            "Investment Amount (₹):",
            min_value=100,
            value=10000,
            step=1000
        )
        curr_price_calc = price_lookup.get(
            invest_coin, {}
        ).get('price', 100000)

        qty_calc = invest_amt / curr_price_calc

        st.metric(
            "Coins you'll get",
            f"{qty_calc:.6f} "
            f"{coin_names.get(invest_coin, '')}")
        st.metric(
            "At current price",
            f"₹{curr_price_calc:,.2f}")

        # Profit scenarios
        st.markdown("#### 📊 Profit Scenarios")
        scenarios = [
            ('2x', 2), ('5x', 5),
            ('10x', 10), ('50x', 50)
        ]
        for label, multiplier in scenarios:
            future_val = invest_amt * multiplier
            profit     = future_val - invest_amt
            st.metric(
                f"At {label}",
                f"₹{future_val:,.0f}",
                f"+₹{profit:,.0f}"
            )

    with col2:
        st.markdown("#### 🔄 Crypto Converter")
        from_coin = st.selectbox(
            "From:",
            list(coin_names.keys()),
            format_func=lambda x:
                coin_names.get(x, x),
            key="from_coin"
        )
        amount_conv = st.number_input(
            "Amount:",
            min_value=0.0,
            value=1.0,
            step=0.1,
            format="%.4f"
        )
        to_options = ['INR (₹)',
                      'USD ($)', 'EUR (€)']
        to_currency = st.selectbox(
            "To:", to_options)

        from_price_inr = price_lookup.get(
            from_coin, {}
        ).get('price', 100000)

        inr_value = amount_conv * from_price_inr

        if to_currency == 'INR (₹)':
            result = inr_value
            symbol = '₹'
        elif to_currency == 'USD ($)':
            result = inr_value / 83.5
            symbol = '$'
        else:
            result = inr_value / 90.2
            symbol = '€'

        st.markdown("---")
        st.markdown(
            f"<h2 style='color:#f39c12;"
            f"text-align:center'>"
            f"{amount_conv} "
            f"{coin_names.get(from_coin, '')} "
            f"= {symbol}{result:,.2f}"
            f"</h2>",
            unsafe_allow_html=True
        )
        st.caption(
            f"1 {coin_names.get(from_coin, '')} "
            f"= ₹{from_price_inr:,.2f}")

st.markdown("---")
st.markdown(
    "Built by **Jyotiraditya** | "
    "Crypto Portfolio Tracker | "
    "Powered by CoinGecko API | "
    "Prices refresh every 5 minutes"
)