"""
تنظیمات مرکزی CryptoAI
حالت پیش‌فرض و اجباری فعلی: Local Paper Trading
هیچ کلید API یا اتصال زنده‌ای در این فایل قرار ندهید.
"""

from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
LOGS_DIR = PROJECT_ROOT / "logs"
BACKUPS_DIR = PROJECT_ROOT / "backups"


@dataclass(frozen=True)
class BotConfig:
    # فقط شبیه‌سازی محلی؛ معامله واقعی ممنوع است.
    trading_mode: str = "LOCAL_PAPER"

    # سرمایه آزمایشی؛ هیچ ارتباطی با موجودی واقعی ندارد.
    initial_paper_balance: float = 1000.0
    quote_currency: str = "USDT"

    # تنظیمات ابتدایی مدیریت ریسک
    max_risk_per_trade_percent: float = 1.0
    max_open_positions: int = 1
    max_daily_loss_percent: float = 3.0

    # نماد پیش‌فرض برای توسعه و تست
    default_symbol: str = "BTCUSDT"


CONFIG = BotConfig()


def ensure_project_directories() -> None:
    """پوشه‌های ضروری پروژه را در صورت نبودن ایجاد می‌کند."""
    for directory in (DATA_DIR, LOGS_DIR, BACKUPS_DIR):
        directory.mkdir(parents=True, exist_ok=True)
