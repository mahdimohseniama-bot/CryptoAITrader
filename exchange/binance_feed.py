"""
binance_feed.py
ماژول ساده برای گرفتن داده کندل واقعی از بایننس (بدون نیاز به API Key).

نکته مهم: برای اجرا روی Termux باید قبلاً:
    pip install python-binance

را انجام داده باشی. اگر نصب نیست، بعد از این مرحله می‌گوییم چطور نصب کنی.
"""

from datetime import datetime
from typing import List, Dict

from binance.client import Client


def get_binance_ohlcv(
    symbol: str = "BTCUSDT",
    interval: str = Client.KLINE_INTERVAL_1MINUTE,
    limit: int = 200,
) -> List[Dict]:
    """
    دریافت کندل‌های واقعی از بایننس و تبدیل به لیست دیکشنری با کلیدهای:
    'open', 'high', 'low', 'close', 'volume'

    خروجی دقیقاً همان فرم مورد استفاده در استراتژی و موتور است.
    """
    # چون فقط داده عمومی می‌خواهیم، API Key خالی می‌گذاریم
    client = Client(api_key=None, api_secret=None)

    klines = client.get_klines(symbol=symbol, interval=interval, limit=limit)

    candles: List[Dict] = []

    for k in klines:
        # ساخت دیکشنری از kline بایننس
        o = float(k[1])
        h = float(k[2])
        l = float(k[3])
        c = float(k[4])
        v = float(k[5])

        candles.append({
            "open": o,
            "high": h,
            "low": l,
            "close": c,
            "volume": v,
        })

    return candles


def quick_test():
    """
    تست سریع برای بررسی اینکه ماژول دیتای واقعی را درست می‌گیرد.
    """
    print("=== Binance Feed Quick Test ===")
    print("Time:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print()

    candles = get_binance_ohlcv(symbol="BTCUSDT", limit=10)
    print(f"Received {len(candles)} candles from Binance.")
    for i, c in enumerate(candles, start=1):
        print(
            f"{i:02d} | O={c['open']:.2f} H={c['high']:.2f} "
            f"L={c['low']:.2f} C={c['close']:.2f} V={c['volume']:.6f}"
        )

    print("Done.")


if __name__ == "__main__":
    quick_test()
