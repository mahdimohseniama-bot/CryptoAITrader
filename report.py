# report.py
import database

def main():
    database.init_db()

    state = database.get_bot_state()
    trades = database.get_all_trades()

    print("====== BOT REPORT ======")
    print(f"USDT Balance : {state['usdt_balance']:.2f}")
    print(f"BTC Balance  : {state['btc_balance']:.6f}")
    print(f"Updated At   : {state['updated_at']}")
    print()

    if not trades:
        print("No trades yet.")
        return

    print("====== TRADES ======")
    total_fees = 0.0

    for trade in trades:
        trade_id, side, price, amount, fee, created_at = trade
        total_fees += fee
        print(
            f"#{trade_id} | {side} | Price: {price:.2f} | "
            f"Amount: {amount:.6f} | Fee: {fee:.4f} | Time: {created_at}"
        )

    print()
    print(f"Total Trades: {len(trades)}")
    print(f"Total Fees  : {total_fees:.4f}")


if __name__ == "__main__":
    main()
