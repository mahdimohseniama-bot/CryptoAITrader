import requests
import time

BASE_URL = "https://api.binance.com"


def get_server_time():
    """Get Binance server time"""
    url = f"{BASE_URL}/api/v3/time"
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    return response.json()


def get_symbol_price(symbol: str):
    """
    Get latest price for a symbol
    example: BTCUSDT
    """
    url = f"{BASE_URL}/api/v3/ticker/price"
    params = {"symbol": symbol.upper()}
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()
    return float(data["price"])


def get_klines(
    symbol: str,
    interval: str = "1m",
    limit: int = 100
):
    """
    Get OHLCV candlesticks

    interval examples:
    1m, 5m, 15m, 1h, 4h, 1d
    """
    url = f"{BASE_URL}/api/v3/klines"
    params = {
        "symbol": symbol.upper(),
        "interval": interval,
        "limit": limit
    }
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    return response.json()


if __name__ == "__main__":
    # Quick self-test
    print("Server time:", get_server_time())
    print("BTC price:", get_symbol_price("BTCUSDT"))
    klines = get_klines("BTCUSDT", "5m", 5)
    print("Last 5 candles:")
    for k in klines:
        print(k)
