import csv

def compute_rsi(closes, period=14):
    rsi_values = [None] * period

    gains = []
    losses = []

    for i in range(1, period + 1):
        diff = closes[i] - closes[i - 1]
        gains.append(max(diff, 0))
        losses.append(abs(min(diff, 0)))

    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period

    rs = avg_gain / avg_loss if avg_loss != 0 else 0
    rsi_values.append(100 - (100 / (1 + rs)))

    for i in range(period + 1, len(closes)):
        diff = closes[i] - closes[i - 1]
        gain = max(diff, 0)
        loss = abs(min(diff, 0))

        avg_gain = (avg_gain * (period - 1) + gain) / period
        avg_loss = (avg_loss * (period - 1) + loss) / period

        rs = avg_gain / avg_loss if avg_loss != 0 else 0
        rsi_values.append(100 - (100 / (1 + rs)))

    return rsi_values


def add_rsi_to_csv(
    input_file="data/BTCUSDT_5m.csv",
    output_file="data/BTCUSDT_5m_rsi.csv",
    period=14
):
    rows = []

    with open(input_file, newline="") as f:
        reader = csv.reader(f)
        headers = next(reader)
        for row in reader:
            rows.append(row)

    closes = [float(r[4]) for r in rows]
    rsi = compute_rsi(closes, period)

    headers.append(f"RSI_{period}")

    for i in range(len(rows)):
        rows[i].append("" if rsi[i] is None else round(rsi[i], 2))

    with open(output_file, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

    print(f"RSI added → {output_file}")


if __name__ == "__main__":
    add_rsi_to_csv()
