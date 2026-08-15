import numpy as np


class SampleStrategy:
    def __init__(self, ema_fast=9, ema_slow=21, rsi_period=14):
        self.ema_fast_period = ema_fast
        self.ema_slow_period = ema_slow
        self.rsi_period = rsi_period

        self.prices = []
        self.ema_fast_value = None
        self.ema_slow_value = None
        self.rsi_value = None

    def _calc_ema(self, closes, period):
        if len(closes) < period:
            return None
        closes_np = np.array(closes, dtype=float)
        k = 2 / (period + 1)
        ema = closes_np[0]
        for price in closes_np[1:]:
            ema = price * k + ema * (1 - k)
        return ema

    def _calc_rsi(self, closes, period):
        if len(closes) <= period:
            return None
        closes_np = np.array(closes, dtype=float)
        deltas = np.diff(closes_np)
        ups = np.where(deltas > 0, deltas, 0.0)
        downs = np.where(deltas < 0, -deltas, 0.0)

        roll_up = np.mean(ups[-period:])
        roll_down = np.mean(downs[-period:])

        if roll_down == 0:
            return 100.0
        rs = roll_up / roll_down
        rsi = 100.0 - (100.0 / (1.0 + rs))
        return rsi

    def generate_signal(self, ohlcv_list):
        # ohlcv_list: لیست دیکشنری {'open','high','low','close','volume'}
        if not ohlcv_list or len(ohlcv_list) < max(self.ema_slow_period, self.rsi_period) + 1:
            return {"signal": "hold"}

        # اینجا دیگر خبری از c[4] نیست؛ فقط از کلید 'close' استفاده می‌کنیم
        closes = [c["close"] for c in ohlcv_list]

        self.ema_fast_value = self._calc_ema(closes, self.ema_fast_period)
        self.ema_slow_value = self._calc_ema(closes, self.ema_slow_period)
        self.rsi_value = self._calc_rsi(closes, self.rsi_period)

        if self.ema_fast_value is None or self.ema_slow_value is None or self.rsi_value is None:
            return {"signal": "hold"}

        if self.ema_fast_value > self.ema_slow_value and 40 <= self.rsi_value <= 70:
            return {"signal": "buy"}
        elif self.ema_fast_value < self.ema_slow_value and 30 <= self.rsi_value <= 60:
            return {"signal": "sell"}
        else:
            return {"signal": "hold"}
