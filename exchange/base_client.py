class BaseClient:
    """
    اینترفیس پایه برای همه کلاینت‌ها (کاغذی، صرافی واقعی، ...).
    TradingEngine فقط با این متدها کار می‌کند.
    """

    def get_price(self, symbol: str):
        """
        باید قیمت فعلی symbol را برگرداند (float).
        """
        raise NotImplementedError

    def buy(self, symbol: str, size: float):
        """
        سفارش خرید (لانگ) به اندازه size.
        خروجی: True/False برای موفقیت.
        """
        raise NotImplementedError

    def sell(self, symbol: str, size: float):
        """
        سفارش فروش (شورت یا بستن لانگ) به اندازه size.
        خروجی: True/False برای موفقیت.
        """
        raise NotImplementedError

    def get_balance(self, asset: str = "USDT"):
        """
        بالانس فعلی asset را برمی‌گرداند.
        """
        raise NotImplementedError
