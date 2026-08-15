import ccxt
import pandas as pd
import time

# در این مرحله اصلاً کلید API نمی‌زنیم تا فقط قیمت عمومی را بگیریم و تست کنیم
exchange = ccxt.binance({
    'enableRateLimit': True,
    'options': {'defaultType': 'future'}
})

def fetch_price():
    try:
        # گرفتن کندل‌های ۱۵ دقیقه اخیر
        bars = exchange.fetch_ohlcv('BTC/USDT', timeframe='15m', limit=20)
        df = pd.DataFrame(bars, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        last_price = df['close'].iloc[-1]
        ma = df['close'].mean()
        return last_price, ma
    except Exception as e:
        return None, str(e)

print("--- در حال تست اتصال و دریافت قیمت ---")

while True:
    price, ma = fetch_price()
    if price:
        status = "صعودی" if price > ma else "نزولی"
        print(f"قیمت: {price} | میانگین: {ma:.2f} | وضعیت: {status}")
    else:
        print(f"خطا در اتصال: {ma}")
    
    time.sleep(10)
