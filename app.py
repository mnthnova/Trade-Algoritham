import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from tvDatafeed import TvDatafeed, Interval 

# --- 1. DATA FETCHING MODULE ---
def fetch_data_tv(ticker, n_bars, interval_str):
    # FIX 1: Initialize inside the function so it doesn't block Streamlit's page load
    tv = TvDatafeed()
    
    interval_map = {
        "1m": Interval.in_1_minute,
        "5m": Interval.in_5_minute,
        "15m": Interval.in_15_minute,
        "1h": Interval.in_1_hour,
        "1d": Interval.in_daily,
        "1wk": Interval.in_weekly
    }
    tv_interval = interval_map.get(interval_str, Interval.in_daily)
    ticker = ticker.replace('.NS', '') 
    
    df = tv.get_hist(symbol=ticker, exchange='NSE', interval=tv_interval, n_bars=min(n_bars, 5000))
    return df

# --- 2. PATTERN & MOMENTUM LOGIC ---
def detect_patterns(df, body_tolerance, momentum_threshold, momentum_lookback):
    df = df.copy()
    
    # Doji Logic (Output 1)
    df['Range'] = df['high'] - df['low']
    df['Body'] = abs(df['open'] - df['close'])
    
    df['Is_Doji'] = np.where(df['Range'] > 0, df['Body'] <= (df['Range'] * body_tolerance), False)
    
    # Momentum Logic (Output 2)
    df['Momentum_%'] = (df['close'] - df['close'].shift(momentum_lookback)) / df['close'].shift(momentum_lookback) * 100
    df['Abs_Momentum'] = abs(df['Momentum_%'])
    
    df['Is_Momentum_Doji'] = df['Is_Doji'] & (df['Abs_Momentum'] >= momentum_threshold)
    
    return df

# --- 3. STREAMLIT UI ---
st.set_page_config(page_title="Doji Momentum Scanner", layout="wide")
st.title("TradingView Data: Doji & Momentum Scanner")

with st.sidebar:
    st.header("Search Parameters")
    
    # FIX 2: Using st.form prevents Streamlit from dropping the button state
    with st.form("scanner_form"):
        ticker_input = st.text_input("NSE Ticker Symbol", value="RELIANCE")
        
        col1, col2 = st.columns(2)
        with col1:
            interval = st.selectbox("Timeframe", options=["1m", "5m", "15m", "1h", "1d", "1wk"], index=4)
        with col2:
            n_bars = st.number_input("Number of Candles", min_value=100, max_value=5000, value=1000, step=100)
            
        st.markdown("---")
        st.header("Algorithm Settings")
        doji_tolerance = st.slider("Doji Body Tolerance (%)", min_value=1.0, max_value=20.0, value=5.0, step=1.0)
        momentum_lookback = st.number_input("Momentum Lookback (Candles)", min_value=1, max_value=50, value=10)
        momentum_threshold = st.number_input("Momentum Threshold (%)", min_value=1.0, max_value=20.0, value=5.0, step=0.5)
        
        # Form submit button
        run_scan = st.form_submit_button("Run Scanner", type="primary", use_container_width=True)

# Main Execution
if run_scan:
    with st.spinner(f"Fetching {interval} data for {ticker_input} via TradingView..."):
        df = fetch_data_tv(ticker_input, int(n_bars), interval)
        
    if df is not None and not df.empty:
        df = detect_patterns(df, doji_tolerance/100.0, momentum_threshold, int(momentum_lookback))
        
        dojis_only = df[df['Is_Doji']].copy()
        momentum_dojis = df[df['Is_Momentum_Doji']].copy()
        
        tab1, tab2 = st.tabs(["📊 Chart Visualization", "🗄️ Raw Data Sets"])
        
        with tab1:
            st.subheader(f"{ticker_input} ({interval}) - Chart")
            
            fig = go.Figure(data=[go.Candlestick(x=df.index, open=df['open'], high=df['high'], low=df['low'], close=df['close'], name='Candles')])
            fig.update_layout(xaxis_rangeslider_visible=False, height=600, template='plotly_dark')
            
            if not dojis_only.empty:
                fig.add_trace(go.Scatter(x=dojis_only.index, y=dojis_only['high'] * 1.002, mode='markers', marker=dict(symbol='triangle-down', size=10, color='yellow'), name='Doji (Output 1)'))
                
            if not momentum_dojis.empty:
                fig.add_trace(go.Scatter(x=momentum_dojis.index, y=momentum_dojis['low'] * 0.998, mode='markers', marker=dict(symbol='triangle-up', size=14, color='cyan'), name='Momentum Doji (Output 2)'))
            
            st.plotly_chart(fig, use_container_width=True)
            
        with tab2:
            colA, colB = st.columns(2)
            with colA:
                st.subheader(f"Output 1: All Dojis ({len(dojis_only)})")
                st.dataframe(dojis_only[['open', 'high', 'low', 'close']])
            with colB:
                st.subheader(f"Output 2: Momentum > {momentum_threshold}% ({len(momentum_dojis)})")
                st.dataframe(momentum_dojis[['close', 'Momentum_%']])
    else:
        st.error(f"Failed to fetch data for {ticker_input}.")