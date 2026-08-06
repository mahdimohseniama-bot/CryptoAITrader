# ai_module.py
from dataclasses import dataclass
from enum import Enum
from typing import List

import pandas as pd


class Signal(Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


@dataclass
class AISignal:
    action: Signal
    confidence: float  # بین 0 و 1
    reason: str


def _ema(prices: List[float], period: int) -> float:
    """
    محاسبه EMA ساده با استفاده از pandas.
    فقط EMA آخر را برمی‌گرداند.
    """
    if len(prices) < period:
        # داده کافی نیست
        return sum(prices) / len(prices)

    s = pd.Series(prices)
    ema_series = s.ewm(span=period, adjust=False).mean()
    return float(ema_series.iloc[-1])


def generate_signal_from_price(current_price: float) -> AISignal:
    """
    نسخه ساده قدیمی برای زمانی که فقط قیمت لحظه‌ای داریم.
    - زیر 64000 => BUY
    - بالای 66000 => SELL
    - بین این دو => HOLD
    """

    if current_price < 64000:
        return AISignal(
            action=Signal.BUY,
            confidence=0.7,
            reason=f"Price ({current_price}) is below 64000 (oversold zone in toy rule)",
        )

    if current_price > 66000:
        return AISignal(
            action=Signal.SELL,
            confidence=0.7,
            reason=f"Price ({current_price}) is above 66000 (overbought zone in toy rule)",
        )

    return AISignal(
        action=Signal.HOLD,
        confidence=0.5,
        reason=f"Price ({current_price}) is between 64000 and 66000 (no clear edge in toy rule)",
    )


def generate_signal_with_ema(prices: List[float]) -> AISignal:
    """
    سیگنال بر اساس کراس EMA:
    - prices: لیست قیمت‌های بسته شدن (قدیمی -> جدید)
    منطق:
      - EMA کوتاه 10 و EMA بلند 21
      - اگر EMA کوتاه از زیر به بالا EMA بلند را قطع کند => BUY
      - اگر EMA کوتاه از بالا به پایین EMA بلند را قطع کند => SELL
      - در غیر این صورت => HOLD
    """

    if len(prices) < 25:
        return AISignal(
            action=Signal.HOLD,
            confidence=0.3,
            reason="Not enough data for EMA calculation",
        )

    ema_short_prev = _ema(prices[:-1], period=10)
    ema_long_prev = _ema(prices[:-1], period=21)

    ema_short_now = _ema(prices, period=10)
    ema_long_now = _ema(prices, period=21)

    # کراس صعودی (BUY)
    if ema_short_prev < ema_long_prev and ema_short_now > ema_long_now:
        return AISignal(
            action=Signal.BUY,
            confidence=0.8,
            reason=f"Bullish EMA crossover: EMA10 {ema_short_now:.2f} crossed above EMA21 {ema_long_now:.2f}",
        )

    # کراس نزولی (SELL)
    if ema_short_prev > ema_long_prev and ema_short_now < ema_long_now:
        return AISignal(
            action=Signal.SELL,
            confidence=0.8,
            reason=f"Bearish EMA crossover: EMA10 {ema_short_now:.2f} crossed below EMA21 {ema_long_now:.2f}",
        )

    return AISignal(
        action=Signal.HOLD,
        confidence=0.5,
        reason=f"No EMA crossover: EMA10={ema_short_now:.2f}, EMA21={ema_long_now:.2f}",
    )
