import csv

PRICE_FILE = "data/BTCUSDT_5m.csv"
SIGNAL_FILE = "data/BTCUSDT_5m_signal.csv"

BASE_CAPITAL = 10000.0
balance = BASE_CAPITAL
profit_wallet = 0.0

RISK_PER_TRADE = 0.01
EMA_PERIOD = 50
ATR_PERIOD = 14

MIN_CONFIDENCE = 70
MAX_CONSECUTIVE_LOSSES = 2

position = None
wins = losses = 0
loss_streak = 0

stats = {
    "no_rsi": 0,
    "low_confidence": 0,
    "ai_lock": 0
}


# ---------- SAFE RSI DETECTOR ----------
def extract_rsi(row):
    for key in row:
        if "rsi" in key.lower():
            try:
                val = row[key].strip()
                if val == "":
                    return None
                return float(val)
            except:
                return None
    return None


def ema(period, data):
    out = [None] * len(data)
    if len(data) < period:
        return out
    k = 2 / (period + 1)
    out[period - 1] = sum(data[:period]) / period
    for i in range(period, len(data)):
        out[i] = data[i] * k + out[i - 1] * (1 - k)
    return out


def atr(period, highs, lows, closes):
    trs = []
    for i in range(1, len(closes)):
        trs.append(max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1])
        ))
    out = [None] * len(closes)
    if len(trs) < period:
        return out
    out[period] = sum(trs[:period]) / period
    for i in range(period + 1, len(trs)):
        out[i] = (out[i - 1] * (period - 1) + trs[i]) / period
    return out


def confidence_score(rsi, price, ema_v, atr_v):
    score = 0
    if 45 < rsi < 65:
        score += 35
    if price > ema_v:
        score += 25
    if abs(price - ema_v) / ema_v < 0.01:
        score += 20
    if atr_v / price > 0.002:
        score += 20
    return score


def run():
    global balance, profit_wallet, position, wins, losses, loss_streak

    prices = list(csv.DictReader(open(PRICE_FILE)))
    signals = list(csv.DictReader(open(SIGNAL_FILE)))

    closes = [float(r["close"]) for r in prices]
    highs = [float(r["high"]) for r in prices]
    lows = [float(r["low"]) for r in prices]

    ema_v = ema(EMA_PERIOD, closes)
    atr_v = atr(ATR_PERIOD, highs, lows, closes)

    for i in range(len(signals)):
        if ema_v[i] is None or atr_v[i] is None:
            continue

        rsi = extract_rsi(signals[i])
        if rsi is None:
            stats["no_rsi"] += 1
            continue

        price = closes[i]
        sig = signals[i].get("signal", "")

        if loss_streak >= MAX_CONSECUTIVE_LOSSES:
            stats["ai_lock"] += 1
            continue

        if position is None and sig == "BUY":
            score = confidence_score(rsi, price, ema_v[i], atr_v[i])
            if score < MIN_CONFIDENCE:
                stats["low_confidence"] += 1
                continue

            risk = balance * RISK_PER_TRADE
            sl = price - atr_v[i] * 1.5
            tp = price + atr_v[i] * 3
            qty = risk / (price - sl)

            position = {"entry": price, "sl": sl, "tp": tp, "qty": qty}

        elif position:
            if price <= position["sl"]:
                balance -= (position["entry"] - position["sl"]) * position["qty"]
                losses += 1
                loss_streak += 1
                position = None

            elif price >= position["tp"]:
                profit = (position["tp"] - position["entry"]) * position["qty"]
                profit_wallet += profit
                wins += 1
                loss_streak = 0
                position = None

    print("\n========== AI TRADER FINAL ==========")
    print(f"Base Capital     : {BASE_CAPITAL:.2f}")
    print(f"Final Balance   : {balance:.2f}")
    print(f"Profit Withdrawn: {profit_wallet:.2f}")
    print(f"Trades          : {wins + losses}")
    print(f"Wins / Losses   : {wins} / {losses}")
    print("------ AI DEBUG ------")
    print(f"No RSI rows     : {stats['no_rsi']}")
    print(f"Low Confidence  : {stats['low_confidence']}")
    print(f"AI Lock Skips   : {stats['ai_lock']}")
    print("====================================\n")


if __name__ == "__main__":
    run()
