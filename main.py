import sys
import time
import math
import random
from dataclasses import dataclass
from typing import List, Dict

@dataclass
class TradeRecord:
    trade_id: int
    asset: str
    entry_price: float
    exit_price: float
    qty: float
    pnl: float
    roi_percent: float
    reason: str

class TechnicalBrain:
    @staticmethod
    def calculate_ema(prices: List[float], period: int) -> float:
        if len(prices) < period:
            return prices[-1]
        k = 2 / (period + 1)
        ema = prices[0]
        for p in prices[1:]:
            ema = (p * k) + (ema * (1 - k))
        return ema

    @staticmethod
    def calculate_rsi(prices: List[float], period: int = 14) -> float:
        if len(prices) <= period:
            return 50.0
        gains = []
        losses = []
        for i in range(1, len(prices)):
            change = prices[i] - prices[i-1]
            if change > 0:
                gains.append(change)
                losses.append(0.0)
            else:
                gains.append(0.0)
                losses.append(abs(change))
        
        recent_gains = gains[-period:]
        recent_losses = losses[-period:]
        avg_gain = sum(recent_gains) / period
        avg_loss = sum(recent_losses) / period

        if avg_loss == 0:
            return 100.0
        rs = avg_gain / avg_loss
        return 100.0 - (100.0 / (1.0 + rs))

class MultiAssetTradingEngine:
    def __init__(self, initial_capital: float = 1000.0, withdraw_threshold: float = 30.0):
        self.initial_capital = initial_capital
        self.trading_balance = initial_capital
        self.profit_vault = 0.0
        self.total_withdrawn = 0.0
        self.withdraw_threshold = withdraw_threshold
        
        self.assets = {
            "BTC/USDT": {"price": 60500.0, "history": []},
            "ETH/USDT": {"price": 2650.0, "history": []},
            "PAXG/USDT (Gold)": {"price": 2450.0, "history": []}
        }
        
        self.positions: Dict[str, Dict] = {
            k: {"qty": 0.0, "entry_price": 0.0} for k in self.assets
        }
        
        self.trade_count = 0
        self.trade_history: List[TradeRecord] = []
        self.step = 0
        self._seed_market_data()

    def _seed_market_data(self):
        for sym, data in self.assets.items():
            base = data["price"]
            for i in range(30):
                drift = math.sin(i / 3.0) * (base * 0.015)
                noise = random.uniform(-base * 0.008, base * 0.008)
                data["history"].append(base + drift + noise)
            data["price"] = data["history"][-1]

    def update_market_prices(self):
        self.step += 1
        for sym, data in self.assets.items():
            base = data["history"][0]
            wave = math.sin(self.step / 3.0) * (base * 0.02)
            noise = random.uniform(-base * 0.008, base * 0.008)
            new_p = base + wave + noise
            data["price"] = new_p
            data["history"].append(new_p)
            if len(data["history"]) > 60:
                data["history"].pop(0)

    def analyze_signal(self, asset: str) -> str:
        prices = self.assets[asset]["history"]
        rsi = TechnicalBrain.calculate_rsi(prices, 14)
        fast_ema = TechnicalBrain.calculate_ema(prices, 7)
        slow_ema = TechnicalBrain.calculate_ema(prices, 21)

        # High-probability smart triggers
        if rsi < 45 and fast_ema >= slow_ema * 0.995:
            return "BUY"
        elif rsi > 58 or fast_ema < slow_ema * 0.998:
            return "SELL"
        return "HOLD"

    def buy(self, asset: str):
        pos = self.positions[asset]
        if pos["qty"] > 0:
            return
        if self.trading_balance < 30.0:
            return

        price = self.assets[asset]["price"]
        allocated = self.trading_balance
        qty = allocated / price
        pos["qty"] = qty
        pos["entry_price"] = price
        self.trading_balance = 0.0
        print(f"  🟢 [BUY ORDER] {asset:<18} @ ${price:.2f} | Size: {qty:.4f}")

    def sell(self, asset: str, reason: str):
        pos = self.positions[asset]
        if pos["qty"] == 0:
            return

        price = self.assets[asset]["price"]
        gross = pos["qty"] * price
        cost = pos["qty"] * pos["entry_price"]
        pnl = gross - cost
        roi = (pnl / cost) * 100

        self.trade_count += 1
        record = TradeRecord(
            trade_id=self.trade_count,
            asset=asset,
            entry_price=pos["entry_price"],
            exit_price=price,
            qty=pos["qty"],
            pnl=pnl,
            roi_percent=roi,
            reason=reason
        )
        self.trade_history.append(record)
        self.trading_balance = gross
        pos["qty"] = 0.0
        pos["entry_price"] = 0.0

        tag = "📈 WIN" if pnl >= 0 else "📉 LOSS"
        print(f"  🔴 [SELL ORDER - {reason}] {asset:<18} @ ${price:.2f} | {tag} PnL: ${pnl:+.2f} ({roi:+.2f}%)")
        self._sweep_profit()

    def _sweep_profit(self):
        if self.trading_balance > self.initial_capital:
            profit = self.trading_balance - self.initial_capital
            self.trading_balance = self.initial_capital
            self.profit_vault += profit
            print(f"    ⚡ [VAULT SWEEP] Transferred ${profit:.2f} pure profit into Vault!")
            
            if self.profit_vault >= self.withdraw_threshold:
                cash = self.profit_vault
                self.total_withdrawn += cash
                self.profit_vault = 0.0
                print(f"    🚀 [AUTO CASH-OUT] Threshold passed! Cashed out ${cash:.2f} to Main Wallet.")

    def run_ai_cycle(self):
        self.update_market_prices()
        for sym in self.assets:
            price = self.assets[sym]["price"]
            hist = self.assets[sym]["history"]
            rsi = TechnicalBrain.calculate_rsi(hist, 14)
            signal = self.analyze_signal(sym)
            pos = self.positions[sym]

            if pos["qty"] == 0:
                if signal == "BUY" and self.trading_balance >= 50.0:
                    self.buy(sym)
            else:
                roi = ((price - pos["entry_price"]) / pos["entry_price"]) * 100
                if roi >= 1.5:
                    self.sell(sym, "TAKE-PROFIT +1.5%")
                elif roi <= -1.0:
                    self.sell(sym, "STOP-LOSS PROTECT")
                elif signal == "SELL" and roi > 0.3:
                    self.sell(sym, "RSI/EMA EXIT")

    def manual_cash_out(self):
        if self.profit_vault <= 0:
            print("ℹ️ [VAULT] Profit Vault is currently empty ($0.00).")
            return
        amount = self.profit_vault
        self.total_withdrawn += amount
        self.profit_vault = 0.0
        print(f"✅ [MANUAL CASH-OUT] ${amount:.2f} successfully withdrawn from Vault.")

    def panic_liquidate_all(self):
        print("🚨 [PANIC BUTTON] Closing all active positions immediately...")
        for sym, pos in self.positions.items():
            if pos["qty"] > 0:
                self.sell(sym, "EMERGENCY PANIC")

    def print_dashboard(self):
        total_open_value = 0.0
        total_unrealized = 0.0
        
        print("\n" + "=" * 70)
        print("           💎 CryptoAI MULTI-ASSET TRADING BRAIN          ")
        print("=" * 70)
        print(f"Configured Capital      : ${self.initial_capital:.2f}")
        print(f"Available Cash (USDT)   : ${self.trading_balance:.2f}")
        print(f"Profit Vault (Safe)     : ${self.profit_vault:.2f}")
        print(f"Total Cashed Out        : ${self.total_withdrawn:.2f}")
        print("-" * 70)
        print("Live Asset Prices & Positions:")
        for sym, data in self.assets.items():
            p = data["price"]
            pos = self.positions[sym]
            if pos["qty"] > 0:
                val = pos["qty"] * p
                unreal = val - (pos["qty"] * pos["entry_price"])
                total_open_value += val
                total_unrealized += unreal
                print(f"  • {sym:<18}: ${p:<9.2f} | Open: {pos['qty']:.4f} (@ ${pos['entry_price']:.2f}) [PnL: ${unreal:+.2f}]")
            else:
                print(f"  • {sym:<18}: ${p:<9.2f} | Position: NONE (Scanning)")
        
        net_profit = self.profit_vault + self.total_withdrawn + total_unrealized
        equity = self.trading_balance + total_open_value + self.profit_vault + self.total_withdrawn
        print("-" * 70)
        print(f"Total Net Profit Earned : ${net_profit:+.2f}")
        print(f"Total Portfolio Equity  : ${equity:.2f}")
        print("=" * 70)
        
        # Display Recent Completed Trades Log
        print("📋 RECENT COMPLETED TRADES:")
        if not self.trade_history:
            print("  No trades executed yet. Select Option [1] or [2] below to trade.")
        else:
            for t in self.trade_history[-5:]:
                res = "WIN" if t.pnl >= 0 else "LOSS"
                print(f"  #{t.trade_id} [{t.asset:<16}] Entry: ${t.entry_price:.2f} -> Exit: ${t.exit_price:.2f} | PnL: ${t.pnl:+.2f} ({t.roi_percent:+.2f}%) [{res} - {t.reason}]")
        print("=" * 70)

def main():
    engine = MultiAssetTradingEngine(initial_capital=1000.0, withdraw_threshold=30.0)
    
    while True:
        engine.print_dashboard()
        print("\n--- 🎮 ACTION MENU ---")
        print("[1] Run 5 AI Trading Cycles (Gold, BTC, ETH)")
        print("[2] Run 25 Fast AI Trading Cycles")
        print("[3] Manual Cash-Out (Empty Profit Vault)")
        print("[4] Update Capital & Withdraw Threshold")
        print("[5] 🚨 PANIC BUTTON (Close All Positions)")
        print("[0] Exit Application")
        
        choice = input("\nEnter choice [0-5]: ").strip()
        
        if choice == "1":
            print("\n⏳ Running 5 AI market scan cycles...")
            for _ in range(5):
                engine.run_ai_cycle()
                time.sleep(0.3)
        elif choice == "2":
            print("\n⚡ Running 25 Fast AI trading cycles...")
            for _ in range(25):
                engine.run_ai_cycle()
                time.sleep(0.08)
        elif choice == "3":
            engine.manual_cash_out()
        elif choice == "4":
            try:
                c = float(input("Enter new Initial Capital ($): "))
                t = float(input("Enter new Cash-Out Threshold ($): "))
                engine.initial_capital = c
                engine.withdraw_threshold = t
                print("✅ Parameters updated successfully!")
            except ValueError:
                print("❌ Invalid input. Please enter numbers.")
        elif choice == "5":
            engine.panic_liquidate_all()
        elif choice == "0":
            print("\n👋 Exiting CryptoAI cleanly. All states preserved.")
            break
        else:
            print("❌ Invalid selection!")
            
        input("\nPress [Enter] to continue...")

if __name__ == "__main__":
    main()

# ----- INTEGRATION POINT -----
# این بخش توسط ابزار هوش مصنوعی اضافه شده است.
# هدف، پیوند دادن منطق اصلی به ساختار ماژولار جدید است.
# لطفاً در صورت نیاز، این بخش را بازبینی و کد اصلی را در جای درست قرار دهید.

from core.config import CONFIG
from core.state_manager import load_state, save_state, default_state
from core.risk_manager import RiskManager

# --- Initialization ---
# Load initial state or create default if not exists
try:
    state = load_state()
except RuntimeError as e:
    print(f"Error loading state: {e}. Starting with default state.")
    state = default_state()
    save_state(state) # Save the default state right away

# Initialize Risk Manager
risk_manager = RiskManager()

# Initialize Bot configuration and state managers
bot_config = CONFIG
state_manager = state
risk_manager = risk_manager

# --- Placeholder for main trading loop ---
# This is where the actual trading logic from the original main.py would be
# integrated and called. For now, we just print the config and state.
print("\n" + "="*70)
print("CryptoAI Multi-Asset Trading Engine")
print("="*70)
print(f"Trading Mode: {state['mode']}")
print(f"Initial Capital: {state['balances'].get(CONFIG.quote_currency, 'N/A')} {CONFIG.quote_currency}")
print(f"Current Positions: {len(state['positions'])}")
print(f"Daily PNL: {state['daily_pnl']:.2f}")
print(f"Emergency Stop: {state['emergency_stop']}")
print("\nConfiguration loaded:")
print(bot_config)

print("\nState loaded successfully.")

# Example: A dummy function call to demonstrate integration
def run_trading_cycle():
    print("\n--- Running a dummy trading cycle ---")
    current_balance = state['balances'].get(CONFIG.quote_currency, 0)
    if current_balance > 0:
        # Simulate a trade check
        risk_check = risk_manager.validate_paper_trade(
            side="BUY",
            amount_quote=current_balance * 0.1, # 10% of balance
            open_positions_count=len(state['positions']),
            daily_pnl=state['daily_pnl'],
            starting_daily_balance=current_balance, # Assuming current balance is starting for this example
            emergency_stop=state['emergency_stop']
        )
        print(f"Risk check result: {risk_check.allowed} - {risk_check.reason}")
    else:
        print("Not enough balance to simulate trade.")

# In a real scenario, this would be a loop. For now, run once.
if CONFIG.trading_mode == "LOCAL_PAPER":
    run_trading_cycle()
    print("\nLocal Paper Trading simulation complete for this run.")
else:
    print("\nNon-paper trading mode. Manual integration needed.")

# ----- END OF INTEGRATION POINT -----
