from datetime import datetime


class TradingEngine:
    """
    موتور ساده ترید برای تست:
    - مدیریت بالانس
    - ورود/خروج پوزیشن
    - محاسبه PnL با TP/SL
    """

    def __init__(
        self,
        symbol: str,
        balance: float = 100.0,
        risk_per_trade: float = 0.02,
        take_profit_ratio: float = 0.02,
        stop_loss_ratio: float = 0.01,
        fee_rate: float = 0.0005,
    ):
        self.symbol = symbol
        self.balance = balance
        self.risk_per_trade = risk_per_trade
        self.take_profit_ratio = take_profit_ratio
        self.stop_loss_ratio = stop_loss_ratio
        self.fee_rate = fee_rate

        # وضعیت پوزیشن
        self.position_size = 0.0
        self.position_side = None  # 'long' یا 'short'
        self.entry_price = None

        # PnL
        self.realized_pnl = 0.0

    def _log(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        print(f"[ENGINE {ts}] {msg}")

    def _open_position(self, side: str, price: float):
        if self.position_side is not None:
            self._log("در حال حاضر پوزیشن باز داریم؛ ابتدا باید بسته شود.")
            return

        risk_amount = self.balance * self.risk_per_trade
        if risk_amount <= 0:
            self._log("سرمایه کافی برای باز کردن پوزیشن وجود ندارد.")
            return

        size = risk_amount / price

        # کارمزد تقریبی ورود
        fee = risk_amount * self.fee_rate
        self.balance -= fee

        self.position_size = size
        self.position_side = side
        self.entry_price = price

        self._log(
            f"باز کردن پوزیشن {side.upper()} | "
            f"Size={self.position_size:.6f} {self.symbol.split('USDT')[0]} | "
            f"Entry={self.entry_price:.2f} | Fee={fee:.4f} | Balance={self.balance:.4f}"
        )

    def _close_position(self, price: float):
        if self.position_side is None:
            self._log("پوزیشنی برای بستن وجود ندارد.")
            return

        # مقدار دلاری پوزیشن
        notional = self.position_size * self.entry_price
        # کارمزد خروج
        fee = notional * self.fee_rate
        self.balance -= fee

        if self.position_side == "long":
            pnl = (price - self.entry_price) * self.position_size
        else:  # short
            pnl = (self.entry_price - price) * self.position_size

        self.realized_pnl += pnl
        self.balance += pnl

        self._log(
            f"بستن پوزیشن {self.position_side.upper()} | "
            f"Exit={price:.2f} | PnL={pnl:.4f} | Fee={fee:.4f} | "
            f"Balance={self.balance:.4f}"
        )

        # ریست وضعیت پوزیشن
        self.position_size = 0.0
        self.position_side = None
        self.entry_price = None

    def step(self, ohlcv_list, signal_info: dict):
        """
        یک قدم از حلقه ترید:
        - آخرین کندل را می‌گیرد
        - براساس سیگنال استراتژی، پوزیشن را باز/بسته می‌کند
        - TP/SL را چک می‌کند
        """
        if not ohlcv_list:
            self._log("لیست کندل خالی است؛ step اجرا نمی‌شود.")
            return

        last_candle = ohlcv_list[-1]
        price = float(last_candle["close"])

        signal = signal_info.get("signal", "hold")

        # اگر پوزیشن باز داریم، TP/SL را چک کنیم
        if self.position_side is not None and self.entry_price is not None:
            if self.position_side == "long":
                tp_price = self.entry_price * (1 + self.take_profit_ratio)
                sl_price = self.entry_price * (1 - self.stop_loss_ratio)

                if price >= tp_price:
                    self._log(
                        f"TP فعال شد برای LONG | price={price:.2f} >= TP={tp_price:.2f}"
                    )
                    self._close_position(price)
                elif price <= sl_price:
                    self._log(
                        f"SL فعال شد برای LONG | price={price:.2f} <= SL={sl_price:.2f}"
                    )
                    self._close_position(price)

            elif self.position_side == "short":
                tp_price = self.entry_price * (1 - self.take_profit_ratio)
                sl_price = self.entry_price * (1 + self.stop_loss_ratio)

                if price <= tp_price:
                    self._log(
                        f"TP فعال شد برای SHORT | price={price:.2f} <= TP={tp_price:.2f}"
                    )
                    self._close_position(price)
                elif price >= sl_price:
                    self._log(
                        f"SL فعال شد برای SHORT | price={price:.2f} >= SL={sl_price:.2f}"
                    )
                    self._close_position(price)

        # تصمیم براساس سیگنال
        if signal == "buy":
            if self.position_side is None:
                self._open_position("long", price)
            elif self.position_side == "short":
                self._log("سیگنال BUY در حالی که SHORT باز است؛ ابتدا می‌بندیم.")
                self._close_position(price)
                self._open_position("long", price)

        elif signal == "sell":
            if self.position_side is None:
                self._open_position("short", price)
            elif self.position_side == "long":
                self._log("سیگنال SELL در حالی که LONG باز است؛ ابتدا می‌بندیم.")
                self._close_position(price)
                self._open_position("short", price)

        else:
            # hold
            self._log(
                f"سیگنال HOLD | price={price:.2f} | "
                f"position={self.position_side} | balance={self.balance:.4f} | "
                f"realized_pnl={self.realized_pnl:.4f}"
            )
