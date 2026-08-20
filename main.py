import sys
import time
import math
import random
import json
import threading
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Dict, Any

# ============================================================
# Optional FastAPI imports
# ============================================================

try:
    from fastapi import FastAPI, Request
    from fastapi.responses import HTMLResponse, JSONResponse
    from fastapi.templating import Jinja2Templates
    import uvicorn

    FASTAPI_AVAILABLE = True
except Exception as fastapi_error:
    FASTAPI_AVAILABLE = False
    FastAPI = None
    Request = None
    HTMLResponse = None
    JSONResponse = None
    Jinja2Templates = None
    uvicorn = None

    print(f"[WARNING] FastAPI is unavailable: {fastapi_error}")


# ============================================================
# Project paths
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
DASHBOARD_DIR = BASE_DIR / "dashboard"
TEMPLATES_DIR = DASHBOARD_DIR / "templates"

DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)
TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# Existing modular project imports
# ============================================================

try:
    from core.config import CONFIG
    from core.state_manager import load_state, save_state, default_state
    from core.risk_manager import RiskManager

    CORE_MODULES_AVAILABLE = True

except Exception as core_error:
    CORE_MODULES_AVAILABLE = False
    CONFIG = None
    load_state = None
    save_state = None
    default_state = None
    RiskManager = None

    print(f"[WARNING] Core modules are unavailable: {core_error}")


# ============================================================
# Global runtime state
# ============================================================

runtime_lock = threading.RLock()

bot_running = False
dashboard_server_started = False
dashboard_server_thread = None

state = None
risk_manager = None
bot_config = CONFIG
state_manager = None


# ============================================================
# Trade record
# ============================================================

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


# ============================================================
# Technical analysis brain
# ============================================================

class TechnicalBrain:

    @staticmethod
    def calculate_ema(prices: List[float], period: int) -> float:
        if not prices:
            return 0.0

        if len(prices) < period:
            return prices[-1]

        k = 2 / (period + 1)
        ema = prices[0]

        for price in prices[1:]:
            ema = (price * k) + (ema * (1 - k))

        return ema

    @staticmethod
    def calculate_rsi(prices: List[float], period: int = 14) -> float:
        if len(prices) <= period:
            return 50.0

        gains = []
        losses = []

        for i in range(1, len(prices)):
            change = prices[i] - prices[i - 1]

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


# ============================================================
# Main trading engine
# ============================================================

class MultiAssetTradingEngine:

    def __init__(
        self,
        initial_capital: float = 1000.0,
        withdraw_threshold: float = 30.0
    ):
        self.initial_capital = float(initial_capital)
        self.trading_balance = float(initial_capital)
        self.profit_vault = 0.0
        self.total_withdrawn = 0.0
        self.withdraw_threshold = float(withdraw_threshold)

        self.assets = {
            "BTC/USDT": {
                "price": 60500.0,
                "history": []
            },
            "ETH/USDT": {
                "price": 2650.0,
                "history": []
            },
            "PAXG/USDT (Gold)": {
                "price": 2450.0,
                "history": []
            }
        }

        self.positions: Dict[str, Dict[str, float]] = {
            asset: {
                "qty": 0.0,
                "entry_price": 0.0
            }
            for asset in self.assets
        }

        self.trade_count = 0
        self.trade_history: List[TradeRecord] = []
        self.step = 0
        self.last_action = "INITIALIZED"
        self.last_error = ""
        self._seed_market_data()

    # --------------------------------------------------------
    # Market simulation
    # --------------------------------------------------------

    def _seed_market_data(self):
        for symbol, data in self.assets.items():
            base = data["price"]

            for i in range(30):
                drift = math.sin(i / 3.0) * (base * 0.015)
                noise = random.uniform(
                    -base * 0.008,
                    base * 0.008
                )

                data["history"].append(base + drift + noise)

            data["price"] = data["history"][-1]

    def update_market_prices(self):
        self.step += 1

        for symbol, data in self.assets.items():
            base = data["history"][0]
            wave = math.sin(self.step / 3.0) * (base * 0.02)
            noise = random.uniform(
                -base * 0.008,
                base * 0.008
            )

            new_price = base + wave + noise

            data["price"] = new_price
            data["history"].append(new_price)

            if len(data["history"]) > 60:
                data["history"].pop(0)

    # --------------------------------------------------------
    # Signal analysis
    # --------------------------------------------------------

    def analyze_signal(self, asset: str) -> str:
        prices = self.assets[asset]["history"]

        rsi = TechnicalBrain.calculate_rsi(prices, 14)
        fast_ema = TechnicalBrain.calculate_ema(prices, 7)
        slow_ema = TechnicalBrain.calculate_ema(prices, 21)

        if rsi < 45 and fast_ema >= slow_ema * 0.995:
            return "BUY"

        if rsi > 58 or fast_ema < slow_ema * 0.998:
            return "SELL"

        return "HOLD"

    # --------------------------------------------------------
    # Buy
    # --------------------------------------------------------

    def buy(self, asset: str):
        with runtime_lock:
            position = self.positions[asset]

            if position["qty"] > 0:
                return False

            if self.trading_balance < 30.0:
                return False

            price = self.assets[asset]["price"]
            allocated = self.trading_balance
            quantity = allocated / price

            position["qty"] = quantity
            position["entry_price"] = price

            self.trading_balance = 0.0
            self.last_action = f"BUY_{asset}"

            print(
                f"  🟢 [BUY ORDER] {asset:<18} "
                f"@ ${price:.2f} | Size: {quantity:.4f}"
            )

            return True

    # --------------------------------------------------------
    # Sell
    # --------------------------------------------------------

    def sell(self, asset: str, reason: str):
        with runtime_lock:
            position = self.positions[asset]

            if position["qty"] == 0:
                return False

            price = self.assets[asset]["price"]
            gross = position["qty"] * price
            cost = position["qty"] * position["entry_price"]

            pnl = gross - cost
            roi = (pnl / cost) * 100 if cost else 0.0

            self.trade_count += 1

            record = TradeRecord(
                trade_id=self.trade_count,
                asset=asset,
                entry_price=position["entry_price"],
                exit_price=price,
                qty=position["qty"],
                pnl=pnl,
                roi_percent=roi,
                reason=reason
            )

            self.trade_history.append(record)
            self.trading_balance = gross

            position["qty"] = 0.0
            position["entry_price"] = 0.0

            self.last_action = f"SELL_{asset}_{reason}"

            tag = "📈 WIN" if pnl >= 0 else "📉 LOSS"

            print(
                f"  🔴 [SELL ORDER - {reason}] "
                f"{asset:<18} @ ${price:.2f} | "
                f"{tag} PnL: ${pnl:+.2f} ({roi:+.2f}%)"
            )

            self._sweep_profit()
            return True

    # --------------------------------------------------------
    # Profit vault
    # --------------------------------------------------------

    def _sweep_profit(self):
        if self.trading_balance > self.initial_capital:
            profit = self.trading_balance - self.initial_capital

            self.trading_balance = self.initial_capital
            self.profit_vault += profit

            print(
                f"    ⚡ [VAULT SWEEP] "
                f"Transferred ${profit:.2f} pure profit into Vault!"
            )

            if self.profit_vault >= self.withdraw_threshold:
                cash = self.profit_vault
                self.total_withdrawn += cash
                self.profit_vault = 0.0

                print(
                    f"    🚀 [AUTO CASH-OUT] "
                    f"Threshold passed! Cashed out "
                    f"${cash:.2f} to Main Wallet."
                )

    # --------------------------------------------------------
    # AI trading cycle
    # --------------------------------------------------------

    def run_ai_cycle(self):
        with runtime_lock:
            self.last_action = "AI_CYCLE_RUNNING"
            self.update_market_prices()

            for symbol in self.assets:
                price = self.assets[symbol]["price"]
                history = self.assets[symbol]["history"]

                signal = self.analyze_signal(symbol)
                position = self.positions[symbol]

                if position["qty"] == 0:
                    if signal == "BUY" and self.trading_balance >= 50.0:
                        self.buy(symbol)

                else:
                    roi = (
                        (price - position["entry_price"])
                        / position["entry_price"]
                    ) * 100

                    if roi >= 1.5:
                        self.sell(symbol, "TAKE-PROFIT +1.5%")

                    elif roi <= -1.0:
                        self.sell(symbol, "STOP-LOSS PROTECT")

                    elif signal == "SELL" and roi > 0.3:
                        self.sell(symbol, "RSI/EMA EXIT")

            self.last_action = "AI_CYCLE_COMPLETED"

    # --------------------------------------------------------
    # Cash out
    # --------------------------------------------------------

    def manual_cash_out(self):
        with runtime_lock:
            if self.profit_vault <= 0:
                self.last_action = "CASH_OUT_EMPTY"

                print(
                    "ℹ️ [VAULT] Profit Vault is currently empty ($0.00)."
                )

                return False

            amount = self.profit_vault

            self.total_withdrawn += amount
            self.profit_vault = 0.0
            self.last_action = "MANUAL_CASH_OUT"

            print(
                f"✅ [MANUAL CASH-OUT] "
                f"${amount:.2f} successfully withdrawn from Vault."
            )

            return True

    # --------------------------------------------------------
    # Panic liquidation
    # --------------------------------------------------------

    def panic_liquidate_all(self):
        with runtime_lock:
            print(
                "🚨 [PANIC BUTTON] "
                "Closing all active positions immediately..."
            )

            for symbol, position in self.positions.items():
                if position["qty"] > 0:
                    self.sell(symbol, "EMERGENCY PANIC")

            self.last_action = "PANIC_LIQUIDATED"

    # --------------------------------------------------------
    # Summary for dashboard/API
    # --------------------------------------------------------

    def get_summary(self) -> Dict[str, Any]:
        with runtime_lock:
            total_open_value = 0.0
            total_unrealized = 0.0
            positions_payload = {}
            assets_payload = {}

            for symbol, data in self.assets.items():
                price = data["price"]
                position = self.positions[symbol]

                quantity = position["qty"]
                entry_price = position["entry_price"]

                open_value = quantity * price
                unrealized = (
                    open_value - (quantity * entry_price)
                    if quantity > 0
                    else 0.0
                )

                total_open_value += open_value
                total_unrealized += unrealized

                positions_payload[symbol] = {
                    "qty": round(quantity, 8),
                    "entry_price": round(entry_price, 4),
                    "current_price": round(price, 4),
                    "open_value": round(open_value, 4),
                    "unrealized_pnl": round(unrealized, 4),
                    "roi_percent": round(
                        (
                            (price - entry_price) / entry_price * 100
                            if entry_price > 0
                            else 0.0
                        ),
                        4
                    )
                }

                assets_payload[symbol] = {
                    "price": round(price, 4),
                    "signal": self.analyze_signal(symbol),
                    "rsi": round(
                        TechnicalBrain.calculate_rsi(
                            data["history"],
                            14
                        ),
                        2
                    ),
                    "ema_fast": round(
                        TechnicalBrain.calculate_ema(
                            data["history"],
                            7
                        ),
                        4
                    ),
                    "ema_slow": round(
                        TechnicalBrain.calculate_ema(
                            data["history"],
                            21
                        ),
                        4
                    )
                }

            net_profit = (
                self.profit_vault
                + self.total_withdrawn
                + total_unrealized
            )

            equity = (
                self.trading_balance
                + total_open_value
                + self.profit_vault
                + self.total_withdrawn
            )

            return {
                "mode": "LOCAL_PAPER",
                "initial_capital": round(self.initial_capital, 4),
                "trading_balance": round(self.trading_balance, 4),
                "profit_vault": round(self.profit_vault, 4),
                "total_withdrawn": round(self.total_withdrawn, 4),
                "withdraw_threshold": round(
                    self.withdraw_threshold,
                    4
                ),
                "open_value": round(total_open_value, 4),
                "unrealized_pnl": round(total_unrealized, 4),
                "net_profit": round(net_profit, 4),
                "equity": round(equity, 4),
                "step": self.step,
                "trade_count": self.trade_count,
                "last_action": self.last_action,
                "last_error": self.last_error,
                "assets": assets_payload,
                "positions": positions_payload,
                "trade_history": [
                    asdict(record)
                    for record in self.trade_history[-20:]
                ]
            }

    # --------------------------------------------------------
    # CLI dashboard
    # --------------------------------------------------------

    def print_dashboard(self):
        with runtime_lock:
            total_open_value = 0.0
            total_unrealized = 0.0

            print("\n" + "=" * 70)
            print(
                "           💎 CryptoAI MULTI-ASSET TRADING BRAIN"
            )
            print("=" * 70)

            print(
                f"Configured Capital      : "
                f"${self.initial_capital:.2f}"
            )
            print(
                f"Available Cash (USDT)   : "
                f"${self.trading_balance:.2f}"
            )
            print(
                f"Profit Vault (Safe)     : "
                f"${self.profit_vault:.2f}"
            )
            print(
                f"Total Cashed Out        : "
                f"${self.total_withdrawn:.2f}"
            )

            print("-" * 70)
            print("Live Asset Prices & Positions:")

            for symbol, data in self.assets.items():
                price = data["price"]
                position = self.positions[symbol]

                if position["qty"] > 0:
                    value = position["qty"] * price
                    unrealized = (
                        value
                        - position["qty"]
                        * position["entry_price"]
                    )

                    total_open_value += value
                    total_unrealized += unrealized

                    print(
                        f"  • {symbol:<18}: "
                        f"${price:<9.2f} | "
                        f"Open: {position['qty']:.4f} "
                        f"(@ ${position['entry_price']:.2f}) "
                        f"[PnL: ${unrealized:+.2f}]"
                    )
                else:
                    print(
                        f"  • {symbol:<18}: "
                        f"${price:<9.2f} | "
                        f"Position: NONE (Scanning)"
                    )

            net_profit = (
                self.profit_vault
                + self.total_withdrawn
                + total_unrealized
            )

            equity = (
                self.trading_balance
                + total_open_value
                + self.profit_vault
                + self.total_withdrawn
            )

            print("-" * 70)
            print(
                f"Total Net Profit Earned : "
                f"${net_profit:+.2f}"
            )
            print(
                f"Total Portfolio Equity  : "
                f"${equity:.2f}"
            )
            print("=" * 70)

            print("📋 RECENT COMPLETED TRADES:")

            if not self.trade_history:
                print(
                    "  No trades executed yet. "
                    "Select Option [1] or [2] below to trade."
                )
            else:
                for trade in self.trade_history[-5:]:
                    result = (
                        "WIN"
                        if trade.pnl >= 0
                        else "LOSS"
                    )

                    print(
                        f"  #{trade.trade_id} "
                        f"[{trade.asset:<16}] "
                        f"Entry: ${trade.entry_price:.2f} "
                        f"-> Exit: ${trade.exit_price:.2f} | "
                        f"PnL: ${trade.pnl:+.2f} "
                        f"({trade.roi_percent:+.2f}%) "
                        f"[{result} - {trade.reason}]"
                    )

            print("=" * 70)


# ============================================================
# Modular state initialization
# ============================================================

def initialize_modular_state():
    global state
    global state_manager
    global risk_manager
    global bot_config

    if not CORE_MODULES_AVAILABLE:
        print(
            "[INFO] Modular core files were not loaded. "
            "The original local paper engine will still run."
        )
        return

    try:
        state = load_state()

    except RuntimeError as error:
        print(
            f"Error loading state: {error}. "
            "Starting with default state."
        )

        state = default_state()
        save_state(state)

    except Exception as error:
        print(
            f"[WARNING] Unexpected state loading error: {error}"
        )

        state = default_state()

    state_manager = state
    risk_manager = RiskManager()
    bot_config = CONFIG


def run_modular_risk_check():
    if not CORE_MODULES_AVAILABLE:
        return None

    if state is None or risk_manager is None or CONFIG is None:
        return None

    try:
        quote_currency = CONFIG.quote_currency
        current_balance = state["balances"].get(
            quote_currency,
            0
        )

        if current_balance <= 0:
            return None

        return risk_manager.validate_paper_trade(
            side="BUY",
            amount_quote=current_balance * 0.1,
            open_positions_count=len(
                state.get("positions", {})
            ),
            daily_pnl=state.get("daily_pnl", 0.0),
            starting_daily_balance=current_balance,
            emergency_stop=state.get(
                "emergency_stop",
                False
            )
        )

    except Exception as error:
        print(
            f"[WARNING] Modular risk check failed: {error}"
        )
        return None


# ============================================================
# FastAPI dashboard
# ============================================================

engine = MultiAssetTradingEngine(
    initial_capital=1000.0,
    withdraw_threshold=30.0
)

app = None
templates = None

if FASTAPI_AVAILABLE:
    app = FastAPI(
        title="CryptoAI Local Paper Trading Dashboard",
        version="1.0.0"
    )

    templates = Jinja2Templates(
        directory=str(TEMPLATES_DIR)
    )


def dashboard_payload():
    with runtime_lock:
        payload = engine.get_summary()
        payload["bot_running"] = bot_running
        payload["fastapi_available"] = FASTAPI_AVAILABLE
        payload["core_modules_available"] = (
            CORE_MODULES_AVAILABLE
        )
        payload["project_path"] = str(BASE_DIR)
        return payload


if FASTAPI_AVAILABLE and app is not None:

    @app.get("/", response_class=HTMLResponse)
    async def dashboard_home(request: Request):
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "request": request,
                "data": dashboard_payload(),
            },
        )

    @app.get("/api/status")
    async def api_status():
        return JSONResponse(
            content=dashboard_payload()
        )

    @app.post("/api/bot/start")
    async def api_bot_start():
        global bot_running

        with runtime_lock:
            bot_running = True
            engine.last_action = "BOT_STARTED_FROM_DASHBOARD"

        return {
            "ok": True,
            "message": (
                "ربات در حالت Local Paper Trading فعال شد."
            ),
            "data": dashboard_payload()
        }

    @app.post("/api/bot/stop")
    async def api_bot_stop():
        global bot_running

        with runtime_lock:
            bot_running = False
            engine.last_action = "BOT_STOPPED_FROM_DASHBOARD"

        return {
            "ok": True,
            "message": (
                "ربات متوقف شد. هیچ معامله واقعی انجام نمی‌شود."
            ),
            "data": dashboard_payload()
        }

    @app.post("/api/bot/cycle")
    async def api_bot_cycle():
        try:
            engine.run_ai_cycle()

            return {
                "ok": True,
                "message": "یک چرخه‌ی Paper Trading اجرا شد.",
                "data": dashboard_payload()
            }

        except Exception as error:
            engine.last_error = str(error)

            return JSONResponse(
                status_code=500,
                content={
                    "ok": False,
                    "error": str(error)
                }
            )

    @app.post("/api/bot/panic")
    async def api_bot_panic():
        try:
            engine.panic_liquidate_all()

            return {
                "ok": True,
                "message": (
                    "تمام پوزیشن‌های Paper Trading بسته شدند."
                ),
                "data": dashboard_payload()
            }

        except Exception as error:
            engine.last_error = str(error)

            return JSONResponse(
                status_code=500,
                content={
                    "ok": False,
                    "error": str(error)
                }
            )

    @app.post("/api/bot/cash-out")
    async def api_cash_out():
        try:
            result = engine.manual_cash_out()

            return {
                "ok": True,
                "cash_out_executed": result,
                "message": (
                    "Cash-Out آزمایشی اجرا شد."
                    if result
                    else "Profit Vault خالی است."
                ),
                "data": dashboard_payload()
            }

        except Exception as error:
            engine.last_error = str(error)

            return JSONResponse(
                status_code=500,
                content={
                    "ok": False,
                    "error": str(error)
                }
            )


# ============================================================
# Web server management
# ============================================================

def run_web_server():
    global dashboard_server_started

    if not FASTAPI_AVAILABLE or app is None:
        print(
            "❌ FastAPI یا Uvicorn نصب نیست."
        )
        return

    if dashboard_server_started:
        print(
            "ℹ️ داشبورد قبلاً اجرا شده است:"
            " http://127.0.0.1:8000"
        )
        return

    dashboard_server_started = True

    print(
        "\n🌐 CryptoAI Dashboard started at:"
        " http://127.0.0.1:8000"
    )
    print(
        "🔒 Mode: LOCAL PAPER TRADING"
    )

    try:
        uvicorn.run(
            app,
            host="127.0.0.1",
            port=8000,
            reload=False,
            log_level="info"
        )

    except Exception as error:
        dashboard_server_started = False
        print(
            f"❌ Web dashboard stopped بسبب خطا: {error}"
        )


def start_web_dashboard_background():
    global dashboard_server_thread

    if not FASTAPI_AVAILABLE:
        print(
            "❌ FastAPI/Uvicorn در محیط فعلی در دسترس نیست."
        )
        return

    if dashboard_server_started:
        print(
            "ℹ️ داشبورد در حال اجراست:"
            " http://127.0.0.1:8000"
        )
        return

    dashboard_server_thread = threading.Thread(
        target=run_web_server,
        name="CryptoAI-WebDashboard",
        daemon=True
    )

    dashboard_server_thread.start()

    time.sleep(1.0)

    print(
        "✅ برای بازکردن داشبورد در مرورگر برو به:"
        " http://127.0.0.1:8000"
    )


# ============================================================
# Main CLI menu
# ============================================================

def main():
    global bot_running

    initialize_modular_state()

    print("\n" + "=" * 70)
    print("CryptoAI Multi-Asset Trading Engine")
    print("=" * 70)
    print("Trading Mode: LOCAL_PAPER")
    print("Real exchange/API trading: DISABLED")

    risk_result = run_modular_risk_check()

    if risk_result is not None:
        try:
            print(
                f"Initial modular risk check: "
                f"{risk_result.allowed} - "
                f"{risk_result.reason}"
            )
        except Exception:
            print(
                f"Initial modular risk check: {risk_result}"
            )

    while True:
        engine.print_dashboard()

        print("\n--- 🎮 ACTION MENU ---")
        print("[1] Run 5 AI Trading Cycles")
        print("[2] Run 25 Fast AI Trading Cycles")
        print("[3] Manual Cash-Out")
        print("[4] Update Capital & Withdraw Threshold")
        print("[5] 🚨 PANIC BUTTON")
        print("[w] Start Web Dashboard")
        print("[s] Show Web/API Status")
        print("[0] Exit Application")

        choice = input(
            "\nEnter choice [0-5/W/S]: "
        ).strip().lower()

        if choice == "1":
            bot_running = True

            print(
                "\n⏳ Running 5 AI market scan cycles..."
            )

            for _ in range(5):
                engine.run_ai_cycle()
                time.sleep(0.3)

            bot_running = False

        elif choice == "2":
            bot_running = True

            print(
                "\n⚡ Running 25 Fast AI trading cycles..."
            )

            for _ in range(25):
                engine.run_ai_cycle()
                time.sleep(0.08)

            bot_running = False

        elif choice == "3":
            engine.manual_cash_out()

        elif choice == "4":
            try:
                capital = float(
                    input(
                        "Enter new Initial Capital ($): "
                    )
                )

                threshold = float(
                    input(
                        "Enter new Cash-Out Threshold ($): "
                    )
                )

                if capital <= 0 or threshold < 0:
                    raise ValueError

                engine.initial_capital = capital
                engine.withdraw_threshold = threshold

                print(
                    "✅ Parameters updated successfully!"
                )

            except ValueError:
                print(
                    "❌ Invalid input. "
                    "Capital must be positive and "
                    "threshold cannot be negative."
                )

        elif choice == "5":
            engine.panic_liquidate_all()
            bot_running = False

        elif choice == "w":
            start_web_dashboard_background()

        elif choice == "s":
            print("\n--- WEB/API STATUS ---")
            print(
                json.dumps(
                    dashboard_payload(),
                    ensure_ascii=False,
                    indent=2
                )
            )

        elif choice == "0":
            bot_running = False

            print(
                "\n👋 Exiting CryptoAI cleanly."
            )
            print(
                "✅ Local paper state remains in memory "
                "for this run."
            )

            break

        else:
            print("❌ Invalid selection!")

        input(
            "\nPress [Enter] to continue..."
        )


# ============================================================
# Correct single entry point
# ============================================================

if __name__ == "__main__":
    main()
