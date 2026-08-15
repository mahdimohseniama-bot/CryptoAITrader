import csv
import sys

# ================= CODEX SNIPER CONFIGURATION =================
DATA_FILE = "data/BTCUSDT_5m.csv"
INITIAL_CAPITAL = 10000.0
RISK_PER_TRADE = 0.02       # ریسک استاندارد ۲ درصد
EMA_PERIOD = 9              # حساسیت متوسط (نه کند، نه خیلی تند)
RSI_PERIOD = 14             # استاندارد جهانی
ATR_PERIOD = 14             # برای محاسبه دقیق نوسان
MIN_SCORE_TO_TRADE = 75     # فقط ورود به معاملات با اطمینان بالا (اسنایپر)

# ================= INDICATOR ENGINE =================
def calculate_indicators(prices, highs, lows):
    # --- EMA ---
    ema = []
    k = 2 / (EMA_PERIOD + 1)
    for i, p in enumerate(prices):
        if i < EMA_PERIOD - 1:
            ema.append(None)
        elif i == EMA_PERIOD - 1:
            ema.append(sum(prices[:EMA_PERIOD]) / EMA_PERIOD)
        else:
            ema.append((p - ema[-1]) * k + ema[-1])

    # --- RSI ---
    rsi = [50.0] * len(prices) # Default
    if len(prices) > RSI_PERIOD:
        deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
        avg_gain = sum(x for x in deltas[:RSI_PERIOD] if x > 0) / RSI_PERIOD
        avg_loss = sum(-x for x in deltas[:RSI_PERIOD] if x < 0) / RSI_PERIOD
        
        for i in range(RSI_PERIOD, len(prices)):
            delta = prices[i] - prices[i-1]
            gain = delta if delta > 0 else 0
            loss = -delta if delta < 0 else 0
            
            avg_gain = (avg_gain * (RSI_PERIOD - 1) + gain) / RSI_PERIOD
            avg_loss = (avg_loss * (RSI_PERIOD - 1) + loss) / RSI_PERIOD
            
            rs = avg_gain / avg_loss if avg_loss != 0 else 0
            rsi[i] = 100 - (100 / (1 + rs))

    # --- ATR ---
    atr = [0.0] * len(prices)
    if len(prices) > ATR_PERIOD:
        tr_list = []
        for i in range(1, len(prices)):
            h, l, c_prev = highs[i], lows[i], prices[i-1]
            tr = max(h-l, abs(h-c_prev), abs(l-c_prev))
            tr_list.append(tr)
        
        # Simple Moving Average of TR for ATR
        for i in range(ATR_PERIOD, len(prices)):
            # Taking a simple slice for robustness in small data
            current_atr = sum(tr_list[i-ATR_PERIOD:i]) / ATR_PERIOD
            atr[i] = current_atr if current_atr > 0 else 1.0

    return ema, rsi, atr

# ================= CODEX INTELLIGENT BRAIN =================
def analyze_market(price, ema, rsi, atr):
    score = 0
    reasons = []

    # 1. Trend Logic (Is price above EMA?)
    if price > ema:
        score += 30
        reasons.append("Uptrend")
    else:
        score -= 20 # Penalize downtrend

    # 2. RSI Logic (Momentum)
    if 50 <= rsi <= 70:
        score += 40
        reasons.append("Strong Momentum")
    elif rsi < 30:
        score += 20
        reasons.append("Oversold Rebound") # Risky but profitable
    elif rsi > 75:
        score -= 50
        reasons.append("Overbought (Danger)")

    # 3. Volatility Check
    if atr > (price * 0.001): # Ensure enough movement
        score += 10
    
    return score, reasons

# ================= SIMULATION CORE =================
def run_codex_system():
    try:
        # Load Data
        rows = list(csv.DictReader(open(DATA_FILE)))
        if not rows: return
        
        closes = [float(r['close']) for r in rows]
        highs = [float(r['high']) for r in rows]
        lows = [float(r['low']) for r in rows]

        # Calculate Indicators
        ema_list, rsi_list, atr_list = calculate_indicators(closes, highs, lows)

        # Simulation Variables
        balance = INITIAL_CAPITAL
        position = None # {entry, sl, tp, qty, is_breakeven}
        history = []
        
        print(f"\n💎 CODEX SNIPER ACTIVATED | Candles: {len(closes)}")
        print(f"📊 Strategy: Smart Trend + Breakeven Logic\n")

        for i in range(20, len(closes)): # Skip warming up
            price = closes[i]
            low = lows[i]
            high = highs[i]
            
            ema = ema_list[i]
            rsi = rsi_list[i]
            atr = atr_list[i]
            
            if ema is None or atr == 0: continue

            # --- 1. MANAGE OPEN POSITION ---
            if position:
                # A) Check Stop Loss
                if low <= position['sl']:
                    exit_price = position['sl']
                    pnl = (exit_price - position['entry']) * position['qty']
                    balance += pnl
                    icon = "🟢" if pnl > 0 else "🔴"
                    print(f"{icon} CLOSE (SL) @ {exit_price:.2f} | PnL: {pnl:.2f}$ | Bal: {balance:.0f}")
                    position = None
                    continue

                # B) Check Take Profit
                if high >= position['tp']:
                    exit_price = position['tp']
                    pnl = (exit_price - position['entry']) * position['qty']
                    balance += pnl
                    print(f"🚀 CLOSE (TP) @ {exit_price:.2f} | PnL: {pnl:.2f}$ | Bal: {balance:.0f}")
                    position = None
                    continue
                
                # C) SMART BREAKEVEN (شاهکار کدکس)
                # If price moves 50% towards TP, move SL to Entry
                profit_distance = price - position['entry']
                target_distance = position['tp'] - position['entry']
                if not position['breakeven'] and profit_distance > (target_distance * 0.4):
                    position['sl'] = position['entry'] + (atr * 0.1) # Slightly above entry to cover fees
                    position['breakeven'] = True
                    print(f"   🛡️ Shield Activated (SL moved to Breakeven)")

            # --- 2. LOOK FOR NEW ENTRY ---
            else:
                score, reasons = analyze_market(price, ema, rsi, atr)
                
                if score >= MIN_SCORE_TO_TRADE:
                    # Risk Management
                    sl_dist = atr * 2.0  # Wide SL to breathe
                    tp_dist = atr * 4.0  # High Reward
                    
                    sl = price - sl_dist
                    tp = price + tp_dist
                    
                    risk_amount = balance * RISK_PER_TRADE
                    qty = risk_amount / sl_dist
                    
                    # Log
                    print(f"⚡ SIGNAL @ {price:.2f} | Score: {score} {reasons}")
                    print(f"   PLAN: SL {sl:.2f} | TP {tp:.2f}")
                    
                    position = {
                        "entry": price, "sl": sl, "tp": tp, 
                        "qty": qty, "breakeven": False
                    }

        # Final Report
        print("\n" + "="*35)
        print(f"🏁 FINAL BALANCE: ${balance:.2f}")
        net_pnl = balance - INITIAL_CAPITAL
        print(f"📈 NET PROFIT   : ${net_pnl:.2f} ({net_pnl/INITIAL_CAPITAL*100:.2f}%)")
        print("="*35)

    except Exception as e:
        print(f"❌ System Error: {e}")

if __name__ == "__main__":
    run_codex_system()






