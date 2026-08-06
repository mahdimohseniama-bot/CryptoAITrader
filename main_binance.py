# main_binance.py
import time
import logging
import config
import database
import signals

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

def run_bot():
    logging.info("=== CryptoAITrader Started (Live Monitoring) ===")
    database.init_db()
    
    while True:
        try:
            # ۱. دریافت سیگنال و وضعیت فعلی
            signal = signals.get_signal()
            state = database.get_bot_state()
            current_price = float(signals.get_klines(config.SYMBOL, config.TIMEFRAME, 1)[0][4])
            
            # ۲. منطق خرید (BUY)
            if state['btc_balance'] <= 0 and signal == "BUY":
                amount_to_buy = state['usdt_balance'] / current_price
                fee = state['usdt_balance'] * 0.001
                database.log_trade("BUY", current_price, amount_to_buy, fee)
                database.update_balance(0, amount_to_buy)
                logging.info(f"🚀 EXECUTED BUY: {amount_to_buy:.6f} BTC at {current_price}")

            # ۳. منطق فروش (SELL) - بر اساس سیگنال یا حد سود/ضرر
            elif state['btc_balance'] > 0:
                entry_price = database.get_last_buy_price()
                profit_pct = ((current_price - entry_price) / entry_price) * 100
                
                # فروش اگر: سیگنال SELL آمد OR سود > 2% OR ضرر > 1.5%
                if signal == "SELL" or profit_pct >= 2.0 or profit_pct <= -1.5:
                    usdt_received = state['btc_balance'] * current_price
                    fee = usdt_received * 0.001
                    final_usdt = usdt_received - fee
                    
                    database.log_trade("SELL", current_price, state['btc_balance'], fee)
                    database.update_balance(final_usdt, 0)
                    
                    exit_reason = "Signal" if signal == "SELL" else "TP/SL"
                    logging.info(f"💰 EXECUTED SELL ({exit_reason}): {final_usdt:.2f} USDT | Profit: {profit_pct:.2f}%")
                else:
                    logging.info(f"Price: {current_price:.2f} | RSI: {signals.calculate_rsi(signals.extract_closes(signals.get_klines(config.SYMBOL, config.TIMEFRAME)), 14):.2f} | PnL: {profit_pct:.2f}% | Signal: {signal}")

            else:
                logging.info(f"Price: {current_price:.2f} | USDT: {state['usdt_balance']:.2f} | Signal: {signal}")

        except Exception as e:
            logging.error(f"Loop Error: {e}")
        
        time.sleep(config.LOOP_INTERVAL)

if __name__ == "__main__":
    run_bot()
