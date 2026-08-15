"""
binance_client.py
کلاینت ساده و تمیز برای کار با API واقعی بایننس.

- بالانس را می‌خواند.
- قیمت مارکت را می‌گیرد.
- سفارش مارکت خرید/فروش می‌فرستد (spot).
- بعداً می‌توانیم برای فیوچرز هم گسترش بدهیم.

این ماژول مستقیماً با TradingEngine کار نمی‌کند؛
فقط یک لایه تمیز برای ارتباط با صرافی است.
"""

from typing import Optional, Dict, Any

from binance.client import Client
from binance.enums import SIDE_BUY, SIDE_SELL, ORDER_TYPE_MARKET

import os
import sys

# اضافه کردن مسیر روت پروژه به sys.path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from config_binance import BINANCE_API_KEY, BINANCE_API_SECRET, BINANCE_ACCOUNT_TYPE


class BinanceClient:
    def __init__(self):
        if not BINANCE_API_KEY or not BINANCE_API_SECRET:
            raise ValueError(
                "BINANCE_API_KEY/BINANCE_API_SECRET خالی است. "
                "لطفاً در config_binance.py مقداردهی کن."
            )

        # برای spot
        self.client = Client(api_key=BINANCE_API_KEY, api_secret=BINANCE_API_SECRET)

    # ----------------- اطلاعات عمومی -----------------

    def get_symbol_price(self, symbol: str) -> float:
        """
        دریافت آخرین قیمت مارکت برای سیمبل.
        """
        ticker = self.client.get_symbol_ticker(symbol=symbol)
        return float(ticker["price"])

    def get_balance(self, asset: str = "USDT") -> float:
        """
        دریافت بالانس آزاد یک دارایی (مثلاً USDT) روی اسپات.
        """
        account_info = self.client.get_account()
        for b in account_info["balances"]:
            if b["asset"] == asset:
                free = float(b["free"])
                return free
        return 0.0

    # ----------------- سفارش مارکت -----------------

    def market_buy(self, symbol: str, quote_amount: float) -> Dict[str, Any]:
        """
        خرید مارکت روی اسپات:

        - symbol مثل "BTCUSDT"
        - quote_amount مقدار پول بر حسب کوین کوت (مثلاً 10 USDT)

        بایننس برای اسپات مارکت، نیاز به مقدار برحسب base یا quote دارد.
        اینجا از پارامتر quoteOrderQty استفاده می‌کنیم.
        """
        order = self.client.order_market_buy(
            symbol=symbol,
            quoteOrderQty=quote_amount,
        )
        return order

    def market_sell(self, symbol: str, base_quantity: float) -> Dict[str, Any]:
        """
        فروش مارکت روی اسپات:

        - symbol مثل "BTCUSDT"
        - base_quantity مقدار کوین پایه (مثلاً 0.001 BTC)

        این‌جا از پارامتر quantity استفاده می‌شود.
        """
        order = self.client.order_market_sell(
            symbol=symbol,
            quantity=base_quantity,
        )
        return order

    # ----------------- ابزار کمکی -----------------

    def get_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """
        دریافت وضعیت یک سفارش با ID.
        """
        return self.client.get_order(symbol=symbol, orderId=order_id)


def quick_test_spot():
    """
    تست ساده:
    - چاپ بالانس USDT
    - چاپ قیمت فعلی BTCUSDT
    """
    print("=== BinanceClient Spot Quick Test ===")

    client = BinanceClient()

    usdt_balance = client.get_balance(asset="USDT")
    btc_price = client.get_symbol_price("BTCUSDT")

    print(f"USDT Balance: {usdt_balance}")
    print(f"BTCUSDT Price: {btc_price}")
    print("Done.")


if __name__ == "__main__":
    quick_test_spot()
