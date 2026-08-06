import csv

INPUT_FILE = "data/BTCUSDT_5m_rsi.csv"
OUTPUT_FILE = "data/BTCUSDT_5m_signal.csv"


def find_rsi_column(fieldnames):
    possible_names = [
        "rsi",
        "RSI",
        "rsi_14",
        "RSI_14"
    ]

    for name in possible_names:
        if name in fieldnames:
            return name

    raise ValueError(
        f"No RSI column found. Available columns: {fieldnames}"
    )


def generate_signal(rsi: float) -> str:
    if rsi < 30:
        return "BUY"
    elif rsi > 70:
        return "SELL"
    else:
        return "HOLD"


def process_signals():
    with open(INPUT_FILE, "r") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        rows = list(reader)

    if not rows:
        print("No data found.")
        return

    rsi_column = find_rsi_column(fieldnames)
    output_fields = fieldnames + ["signal"]

    with open(OUTPUT_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=output_fields)
        writer.writeheader()

        for row in rows:
            rsi_raw = row.get(rsi_column, "").strip()

            # ✅ اگر RSI خالی بود → ردش کن
            if rsi_raw == "":
                continue

            try:
                rsi_value = float(rsi_raw)
            except ValueError:
                continue

            row["signal"] = generate_signal(rsi_value)
            writer.writerow(row)

    print(f"Signals generated → {OUTPUT_FILE}")


if __name__ == "__main__":
    process_signals()

