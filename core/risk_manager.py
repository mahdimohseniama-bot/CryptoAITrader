"""
قوانین پایه مدیریت ریسک برای Local Paper Trading.
این ماژول هیچ سفارشی به صرافی ارسال نمی‌کند.
"""

from dataclasses import dataclass

from core.config import CONFIG


@dataclass(frozen=True)
class RiskCheck:
    allowed: bool
    reason: str


class RiskManager:
    """کنترل‌های اولیه پیش از ثبت معامله آزمایشی."""

    def validate_paper_trade(
        self,
        *,
        side: str,
        amount_quote: float,
        open_positions_count: int,
        daily_pnl: float,
        starting_daily_balance: float,
        emergency_stop: bool,
    ) -> RiskCheck:
        side = side.upper().strip()

        if CONFIG.trading_mode != "LOCAL_PAPER":
            return RiskCheck(False, "حالت پروژه باید فقط LOCAL_PAPER باشد.")

        if emergency_stop:
            return RiskCheck(False, "Emergency Stop فعال است؛ معامله جدید مجاز نیست.")

        if side not in {"BUY", "SELL"}:
            return RiskCheck(False, "نوع معامله باید BUY یا SELL باشد.")

        if amount_quote <= 0:
            return RiskCheck(False, "مقدار معامله باید بزرگ‌تر از صفر باشد.")

        if open_positions_count >= CONFIG.max_open_positions:
            return RiskCheck(
                False,
                f"حداکثر تعداد پوزیشن باز ({CONFIG.max_open_positions}) رسیده است.",
            )

        if starting_daily_balance <= 0:
            return RiskCheck(False, "موجودی ابتدای روز نامعتبر است.")

        daily_loss_percent = max(0.0, (-daily_pnl / starting_daily_balance) * 100)

        if daily_loss_percent >= CONFIG.max_daily_loss_percent:
            return RiskCheck(
                False,
                f"حد ضرر روزانه فعال است ({daily_loss_percent:.2f}%).",
            )

        max_trade_value = starting_daily_balance * (
            CONFIG.max_risk_per_trade_percent / 100
        )

        if amount_quote > max_trade_value:
            return RiskCheck(
                False,
                "مقدار معامله از سقف ریسک هر معامله بیشتر است: "
                f"{max_trade_value:.2f} {CONFIG.quote_currency}",
            )

        return RiskCheck(True, "تأیید شد: معامله فقط برای Paper Trading مجاز است.")
