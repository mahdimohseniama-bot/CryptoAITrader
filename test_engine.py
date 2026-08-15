"""
test_engine.py
تست موتور ترید روی داده واقعی بایننس (فقط دیتا، بدون ارسال سفارش واقعی).

- از exchange.binance_feed.get_binance_ohlcv برای گرفتن کندل‌ها استفاده می‌کند.
- استراتژی SampleStrategy روی این داده‌ها سیگنال تولید می‌کند.
- TradingEngine فقط شبیه‌سازی پوزیشن و PnL را انجام می‌دهد.
"""

import time
from datetime import datetime

from core.engine import TradingEngine
from strategies.sample_strategy import SampleStrategy
from exchange.binance_feed import get_binance_ohlcv


def main():
    print("=== CryptoAITrader | ENGINE TEST on Binance Real Data ===")
    print("Time:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print()

    symbol = "BTCUSDT"

    strategy = SampleStrategy(ema_fast=9, ema_slow=21, rsi_period=14)

    engine = TradingEngine(
        symbol=symbol,
        balance=100.0,
        risk_per_trade=0.02,
        take_profit_ratio=0.02,
        stop_loss_ratio=0.01,
        fee_rate=0.0005,
    )

    print(f"[INIT] Fetching initial candles for {symbol} from Binance...")
    ohlcv_data = get_binance_ohlcv(symbol=symbol, limit=200)
    print(f"[INIT] Received {len(ohlcv_data)} candles.")
    print("[INIT] Warming up indicators on historical data...")
    print()

    # گرم کردن اندیکاتورها با آخرین 150 کندل
    warmup_candles = ohlcv_data[-150:]
    for i in range(len(warmup_candles)):
        sub_list = warmup_candles[: i + 1]
        strategy.generate_signal(sub_list)

    print("[INIT] Warmup done.\n")

    steps = 15
    print(f"[LOOP] Starting {steps} steps using refreshed Binance data...\n")

    for step in range(1, steps + 1):
        print(f"--- Live Step {step}/{steps} ---")

        # در هر استپ، آخرین 200 کندل جدید از بایننس می‌گیریم
        latest_ohlcv = get_binance_ohlcv(symbol=symbol, limit=200)

        # تولید سیگنال بر اساس کل دیتای دریافتی
        signal_info = strategy.generate_signal(latest_ohlcv)

        # اجرای یک استپ در موتور با آخرین دیتای واقعی
        engine.step(latest_ohlcv, signal_info)

        last_candle = latest_ohlcv[-1]
        price = last_candle["close"]

        print(f"Price: {price:.2f}")
        print(f"Signal: {signal_info.get('signal', 'hold')}")
        print(
            f"Balance: {engine.balance:.4f} | Position: {engine.position_side} "
            f"| Entry: {engine.entry_price} | PnL: {engine.realized_pnl:.4f}"
        )
        print()

        # کمی صبر بین استپ‌ها (مثلاً 5 ثانیه)
        time.sleep(5)

    print("=== Test loop finished ===")
    print(f"Final Balance: {engine.balance:.4f}")
    print(f"Total Realized PnL: {engine.realized_pnl:.4f}")
    print("Done.")


if __name__ == "__main__":
    main()
