import random
from exchange.base_client import BaseClient


class PaperClient(BaseClient):
    """
    کلاینت کاغذی ساده برای تست ربات.

    - نگه‌داری یک balance بر حسب USDT
    - تولید قیمت مصنوعی BTC/USDT با روند صعودی + نویز
    - متدهای buy/sell فقط سایز را چک می‌کنند؛
      PnL توسط TradingEngine حساب شده و روی balance اعمال می‌شود.
    """

    def __init__(self, balance: float = 1000.0, start_price: float = 100.0):
        self.balance = balance
        self.price = start_price

    def get_price(self, symbol: str):
        """
        قیمت مصنوعی را هر بار کمی بالا/پایین می‌بریم تا نوسان ایجاد شود.
        """
        drift = 1.0                   # روند اصلی
        noise = random.uniform(-2, 2) # نویز تصادفی
        self.price += drift + noise
        if self.price <= 0:
            self.price = 1.0
        return round(self.price, 2)

    def buy(self, symbol: str, size: float):
        """
        سفارش BUY کاغذی.
        برای سادگی فقط چک می‌کنیم سایز مثبت باشد.
        """
        if size <= 0:
            return False
        return True

    def sell(self, symbol: str, size: float):
        """
        سفارش SELL کاغذی.
        """
        if size <= 0:
            return False
        return True

    def get_balance(self, asset: str = "USDT"):
        """
        برگرداندن موجودی فعلی (کاغذی).
        """
        return self.balance
