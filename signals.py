# signals.py
import requests
import config


def get_klines(symbol, interval, limit=100):
    url = "https://api.binance.com/api/v3/klines"
    params = {
        "symbol": symbol,
        "interval": interval,
        "limit": limit,
    }
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    return response.json()


def extract_closes(klines):
    return [float(k[4]) for k in klines]


def calculate_ema(prices, period):
    if len(prices) < period:
        return None

    multiplier = 2 / (period + 1)
    ema = sum(prices[:period]) / period

    for price in prices[period:]:
        ema = (price - ema) * multiplier + ema

    return ema


def calculate_rsi(prices, period=14):
    if len(prices) < period + 1:
        return None

    gains = []
    losses = []

    for i in range(1, period + 1):
        diff = prices[i] - prices[i - 1]
        if diff >= 0:
            gains.append(diff)
            losses.append(0.0)
        else:
            gains.append(0.0)
            losses.append(abs(diff))

    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period

    for i in range(period + 1, len(prices)):
        diff = prices[i] - prices[i - 1]
        gain = max(diff, 0.0)
        loss = max(-diff, 0.0)

        avg_gain = ((avg_gain * (period - 1)) + gain) / period
        avg_loss = ((avg_loss * (period - 1)) + loss) / period

    if avg_loss == 0:
        return 100.0

    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


def get_signal():
    try:
        klines = get_klines(config.SYMBOL, config.TIMEFRAME, 100)
        closes = extract_closes(klines)

        rsi = calculate_rsi(closes, config.RSI_PERIOD)
        ema_fast = calculate_ema(closes, config.EMA_FAST)
        ema_slow = calculate_ema(closes, config.EMA_SLOW)

        if rsi is None or ema_fast is None or ema_slow is None:
            return "HOLD"

        # برای تست سریع خرید
        if rsi <= 40:
            return "BUY"

        if rsi >= 60:
            return "SELL"

        return "HOLD"
    except Exception:
        return "HOLD"

