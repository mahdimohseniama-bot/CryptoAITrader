import csv
import math

CONFIG = {
    "DATA_FILE": "data/BTCUSDT_5m.csv",

    "INITIAL_CAPITAL": 10000.0,
    "RISK_PER_TRADE": 0.03,     # تهاجمی‌تر
    "LEVERAGE": 1,

    "EMA_FAST": 9,
    "EMA_SLOW": 21,
    "RSI_PERIOD": 14,
    "MACD_FAST": 12,
    "MACD_SLOW": 26,
    "MACD_SIGNAL": 9,
    "ATR_PERIOD": 14,

    "MIN_SCORE": 55,            # نرم‌تر برای معاملات بیشتر
    "RR_BASE": 2.8,             # RR پایه
    "TP_ATR_MULT": 4.5,         # حد سود
    "SL_ATR_MULT": 1.6,         # حد ضرر

    "FEE_RATE": 0.0004,
    "SLIPPAGE": 0.0003,

    "WITHDRAW_PROFIT_AFTER": 0.01,  # هر 1% سود خارج می‌شود
    "MAX_DAILY_LOSS": 0.07,          # حفاظتی

    "DEBUG": True
}

class IndicatorEngine:
    @staticmethod
    def ema(data, period):
        ema = []
        k = 2 / (period + 1)
        for i, price in enumerate(data):
            if i < period - 1:
                ema.append(None)
            elif i == period - 1:
                ema.append(sum(data[:period]) / period)
            else:
                ema.append((price - ema[-1]) * k + ema[-1])
        return ema

    @staticmethod
    def rsi(data, period):
        rsi = [50.0] * len(data)
        if len(data) > period:
            deltas = [data[i] - data[i-1] for i in range(1, len(data))]
            gains = [max(d, 0) for d in deltas]
            losses = [max(-d, 0) for d in deltas]
            avg_gain = sum(gains[:period]) / period
            avg_loss = sum(losses[:period]) / period
            for i in range(period, len(data)):
                delta = data[i] - data[i-1]
                gain = max(delta, 0)
                loss = max(-delta, 0)
                avg_gain = (avg_gain * (period - 1) + gain) / period
                avg_loss = (avg_loss * (period - 1) + loss) / period
                rs = avg_gain / avg_loss if avg_loss != 0 else 0
                rsi[i] = 100 - (100 / (1 + rs))
        return rsi

    @staticmethod
    def atr(highs, lows, closes, period):
        tr = [0.0] * len(closes)
        for i in range(1, len(closes)):
            tr[i] = max(highs[i]-lows[i], abs(highs[i]-closes[i-1]), abs(lows[i]-closes[i-1]))
        atr = [0.0] * len(closes)
        if len(closes) > period:
            atr[period] = sum(tr[1:period+1]) / period
            for i in range(period + 1, len(closes)):
                atr[i] = (atr[i-1] * (period - 1) + tr[i]) / period
        return atr

    @staticmethod
    def macd(closes, fast, slow, signal):
        ema_fast = IndicatorEngine.ema(closes, fast)
        ema_slow = IndicatorEngine.ema(closes, slow)
        macd_line = []
        signal_line = []
        hist = []
        for i in range(len(closes)):
            if ema_fast[i] is None or ema_slow[i] is None:
                macd_line.append(None)
                signal_line.append(None)
                hist.append(None)
            else:
                m_val = ema_fast[i] - ema_slow[i]
                macd_line.append(m_val)
                valid_macd = [x for x in macd_line if x is not None]
                if len(valid_macd) >= signal:
                    if len(valid_macd) == signal:
                        s_val = sum(valid_macd) / signal
                    else:
                        prev_s = signal_line[i-1] if signal_line[i-1] is not None else sum(valid_macd[:signal])/signal
                        s_val = (m_val - prev_s) * (2/(signal+1)) + prev_s
                    signal_line.append(s_val)
                    hist.append(m_val - s_val)
                else:
                    signal_line.append(None)
                    hist.append(None)
        return macd_line, signal_line, hist

def score_signal(price, ema_fast, ema_slow, rsi, macd_hist):
    score = 0
    if price > ema_fast:
        score += 20
    if ema_fast and ema_slow and ema_fast > ema_slow:
        score += 20
    if 45 <= rsi <= 72:
        score += 20
    if macd_hist is not None and macd_hist > 0:
        score += 20
    if price > ema_fast and macd_hist is not None and macd_hist > 0 and 50 < rsi < 70:
        score += 20
    return score

def run_backtest():
    rows = list(csv.DictReader(open(CONFIG["DATA_FILE"])))
    if not rows:
        print("No data")
        return

    closes = [float(r['close']) for r in rows]
    highs  = [float(r['high']) for r in rows]
    lows   = [float(r['low']) for r in rows]

    eng = IndicatorEngine()
    ema_fast = eng.ema(closes, CONFIG["EMA_FAST"])
    ema_slow = eng.ema(closes, CONFIG["EMA_SLOW"])
    rsi = eng.rsi(closes, CONFIG["RSI_PERIOD"])
    atr = eng.atr(highs, lows, closes, CONFIG["ATR_PERIOD"])
    _, _, macd_hist = eng.macd(closes, CONFIG["MACD_FAST"], CONFIG["MACD_SLOW"], CONFIG["MACD_SIGNAL"])

    principal = CONFIG["INITIAL_CAPITAL"]
    vault = 0.0
    equity = principal
    position = None
    wins = losses = 0

    score_log = []
    signals = 0
    rejected_none = 0
    rejected_atr = 0

    for i in range(30, len(closes)):
        price = closes[i]

        if position:
            high = highs[i]
            low = lows[i]

            if high >= position['tp']:
                exit_price = position['tp'] * (1 - CONFIG["SLIPPAGE"])
                pnl = (exit_price - position['entry']) * position['qty']
                fee = (position['entry'] + exit_price) * position['qty'] * CONFIG["FEE_RATE"]
                pnl -= fee
                equity += pnl
                wins += 1 if pnl >= 0 else 0
                losses += 1 if pnl < 0 else 0
                position = None

            elif low <= position['sl']:
                exit_price = position['sl'] * (1 - CONFIG["SLIPPAGE"])
                pnl = (exit_price - position['entry']) * position['qty']
                fee = (position['entry'] + exit_price) * position['qty'] * CONFIG["FEE_RATE"]
                pnl -= fee
                equity += pnl
                wins += 1 if pnl >= 0 else 0
                losses += 1 if pnl < 0 else 0
                position = None

        else:
            if ema_fast[i] is None or ema_slow[i] is None or macd_hist[i] is None:
                rejected_none += 1
                continue
            if atr[i] == 0:
                rejected_atr += 1
                continue

            score = score_signal(price, ema_fast[i], ema_slow[i], rsi[i], macd_hist[i])
            score_log.append(score)

            if score >= CONFIG["MIN_SCORE"]:
                sl_dist = atr[i] * CONFIG["SL_ATR_MULT"]
                tp_dist = atr[i] * CONFIG["TP_ATR_MULT"]

                sl = price - sl_dist
                tp = price + tp_dist

                risk_amt = equity * CONFIG["RISK_PER_TRADE"]
                qty = risk_amt / sl_dist

                entry_price = price * (1 + CONFIG["SLIPPAGE"])
                position = {"entry": entry_price, "sl": sl, "tp": tp, "qty": qty}
                signals += 1

        # Profit Vault Logic
        if equity > principal * (1 + CONFIG["WITHDRAW_PROFIT_AFTER"]):
            withdraw = equity - principal
            vault += withdraw
            equity = principal

    # Force Exit
    if position:
        exit_price = closes[-1] * (1 - CONFIG["SLIPPAGE"])
        pnl = (exit_price - position['entry']) * position['qty']
        fee = (position['entry'] + exit_price) * position['qty'] * CONFIG["FEE_RATE"]
        pnl -= fee
        equity += pnl
        wins += 1 if pnl >= 0 else 0
        losses += 1 if pnl < 0 else 0
        position = None

    net = (equity + vault) - CONFIG["INITIAL_CAPITAL"]
    total_trades = wins + losses
    win_rate = wins / total_trades * 100 if total_trades else 0

    print("\n==== RESULT ====")
    print(f"Final Principal: {equity:.2f}")
    print(f"Vault (Withdrawn Profit): {vault:.2f}")
    print(f"Total Equity: {equity + vault:.2f}")
    print(f"Net Profit: {net:.2f}")
    print(f"Trades: {total_trades} | Wins: {wins} | Losses: {losses}")
    print(f"Win Rate: {win_rate:.2f}%")

    if CONFIG["DEBUG"]:
        print("\n==== DEBUG ====")
        print(f"Rejected (None indicators): {rejected_none}")
        print(f"Rejected (ATR=0): {rejected_atr}")
        if score_log:
            print(f"Score Avg: {sum(score_log)/len(score_log):.2f}")
            print(f"Score Max: {max(score_log)}")
            print(f"Score Min: {min(score_log)}")
        print(f"Signals Passed: {signals}")

if __name__ == "__main__":
    run_backtest()
