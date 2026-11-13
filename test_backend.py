from tvDatafeed import TvDatafeed, Interval

print("1. Initializing tvdatafeed (Watch for hanging here...)")
# If it hangs here, tvdatafeed is struggling to connect to TradingView as a guest
tv = TvDatafeed() 

print("\n2. Requesting RELIANCE from NSE...")
# If it hangs here, it's a symbol/exchange mismatch or rate limit
df = tv.get_hist(symbol='RELIANCE', exchange='NSE', interval=Interval.in_15_minute, n_bars=100)

print("\n3. Evaluating Response:")
if df is not None and not df.empty:
    print("✅ SUCCESS! Data retrieved.")
    print(df.head())
else:
    print("❌ FAILED. Dataframe is empty or None. TradingView might be blocking the guest request.")