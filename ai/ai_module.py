from dataclasses import dataclass
from enum import Enum
from typing import List

class SignalAction(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"
    TAKE_PROFIT = "TAKE_PROFIT"
    STOP_LOSS = "STOP_LOSS"

@dataclass
class Signal:
    action: SignalAction
    confidence: float
    reason: str

def calculate_rsi(prices: List[float], period: int = 14) -> float:
    if len(prices) < period + 1:
        return 50.0

    gains = []
    losses = []

    for i in range(1, len(prices)):
        change = prices[i] - prices[i - 1]
        if change >= 0:
            gains.append(change)
            losses.append(0)
        else:
            gains.append(0)
            losses.append(abs(change))

    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period

    if avg_loss == 0:
        return 100.0

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def calculate_sma(prices: List[float], period: int) -> float:
    if len(prices) < period:
        return sum(prices) / len(prices)
    return sum(prices[-period:]) / period

def generate_signal_from_prices(prices: List[float]) -> Signal:
    if len(prices) < 10:
        return Signal(SignalAction.HOLD, 0.0, "Not enough price data")

    current_price = prices[-1]
    sma_short = calculate_sma(prices, 5)
    sma_long = calculate_sma(prices, 10)
    rsi = calculate_rsi(prices, 14)

    trend_up = sma_short > sma_long
    trend_down = sma_short < sma_long

    # فروش سریع در اشباع خرید
    if rsi >= 75 and trend_down:
        return Signal(
            SignalAction.TAKE_PROFIT,
            0.92,
            f"RSI high ({rsi:.2f}) and trend weakening"
        )

    # حد ضرر / خروج سریع
    if rsi <= 25 and trend_down:
        return Signal(
            SignalAction.STOP_LOSS,
            0.90,
            f"RSI low ({rsi:.2f}) and downtrend confirmed"
        )

    # خرید
    if trend_up and 35 <= rsi <= 65:
        return Signal(
            SignalAction.BUY,
            0.85,
            f"Uptrend confirmed with RSI {rsi:.2f}"
        )

    # فروش / خروج
    if trend_down and rsi < 50:
        return Signal(
            SignalAction.SELL,
            0.80,
            f"Downtrend confirmed with RSI {rsi:.2f}"
        )

    return Signal(
        SignalAction.HOLD,
        0.50,
        f"No strong setup | RSI={rsi:.2f}"
    )
