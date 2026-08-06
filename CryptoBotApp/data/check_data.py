import csv

def check_csv_data(file_path):
    try:
        with open(file_path, 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        print(f"✅ Data file '{file_path}' opened successfully.")
        print(f"📊 Total rows found: {len(rows)}")

        if not rows:
            print("❌ File is empty or contains only headers.")
            return

        print("\n--- First 5 rows (data sample) ---")
        for i, row in enumerate(rows[:5]):
            print(f"Row {i+1}: {row}")
        print("------------------------------------\n")

        # Check for 'close' column and try to parse it
        if 'close' in rows[0]:
            try:
                test_close_value = float(rows[0]['close'])
                print(f"✅ 'close' column found. First value: {test_close_value}")
            except ValueError:
                print("❌ 'close' column found, but values are not numbers.")
        else:
            print("❌ 'close' column not found in the data.")

    except FileNotFoundError:
        print(f"❌ ERROR: Data file '{file_path}' not found. Please ensure it exists.")
    except Exception as e:
        print(f"❌ An unexpected error occurred: {e}")

if __name__ == "__main__":
    check_csv_data("data/BTCUSDT_5m.csv")
