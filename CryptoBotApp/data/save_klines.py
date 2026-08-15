import csv
from data.binance_client import get_klines


def save_klines_to_csv(
    symbol: str = "BTCUSDT",
    interval: str = "5m",
    limit: int = 100
):
    klines = get_klines(symbol, interval, limit)

    filename = f"data/{symbol}_{interval}.csv"
    headers = [
        "open_time",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "close_time",
        "quote_volume",
        "trades",
        "taker_buy_base",
        "taker_buy_quote",
        "ignore"
    ]

    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(klines)

    print(f"Saved {len(klines)} candles to {filename}")


if __name__ == "__main__":
    save_klines_to_csv()
