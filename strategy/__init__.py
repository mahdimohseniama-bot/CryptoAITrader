from dataclasses import dataclass
from enum import Enum, auto


class SignalAction(Enum):
    BUY = auto()
    SELL = auto()
    HOLD = auto()


@dataclass
class TradingSignal:
    action: SignalAction
    confidence: float = 0.0
    reason: str = ""


def generate_signal_from_prices(prices):
    if not prices or len(prices) < 20:
        return TradingSignal(
            action=SignalAction.HOLD,
            confidence=0.0,
            reason="not_enough_data",
        )

    short_ma = sum(prices[-5:]) / 5
    long_ma = sum(prices[-20:]) / 20

    if short_ma > long_ma:
        return TradingSignal(
            action=SignalAction.BUY,
            confidence=0.7,
            reason="short_ma_above_long_ma",
        )

    if short_ma < long_ma:
        return TradingSignal(
            action=SignalAction.SELL,
            confidence=0.7,
            reason="short_ma_below_long_ma",
        )

    return TradingSignal(
        action=SignalAction.HOLD,
        confidence=0.5,
        reason="moving_averages_equal",
    )
