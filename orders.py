import logging
from binance.exceptions import BinanceAPIException

from database import get_balance, update_balances, record_trade

logger = logging.getLogger(__name__)


def place_order(client, symbol, side, paper_trade, order_amount_usdt):
    """
    returns: (success, pnl_usdt)
    """
    try:
        ticker = client.get_symbol_ticker(symbol=symbol)
        price = float(ticker["price"])

        if paper_trade:
            usdt_balance = get_balance("USDT")
            btc_balance = get_balance("BTC")

            if side == "BUY":
                if usdt_balance < order_amount_usdt:
                    logger.warning("[PAPER ORDER] BUY failed: not enough USDT")
                    return False, 0.0

                btc_bought = order_amount_usdt / price
                new_usdt = usdt_balance - order_amount_usdt
                new_btc = btc_balance + btc_bought

                update_balances(new_usdt, new_btc)
                record_trade(symbol, side, order_amount_usdt, 0.0)

                logger.info(
                    f"[PAPER ORDER] BUY {symbol} | "
                    f"price={price:.2f} | "
                    f"spent={order_amount_usdt:.2f} USDT | "
                    f"btc+={btc_bought:.8f}"
                )
                return True, 0.0

            elif side == "SELL":
                if btc_balance <= 0:
                    logger.warning("[PAPER ORDER] SELL failed: no BTC balance")
                    return False, 0.0

                btc_to_sell = order_amount_usdt / price
                if btc_to_sell > btc_balance:
                    btc_to_sell = btc_balance

                usdt_received = btc_to_sell * price
                new_btc = btc_balance - btc_to_sell
                new_usdt = usdt_balance + usdt_received

                update_balances(new_usdt, new_btc)
                pnl_usdt = 0.0
                record_trade(symbol, side, usdt_received, pnl_usdt)

                logger.info(
                    f"[PAPER ORDER] SELL {symbol} | "
                    f"price={price:.2f} | "
                    f"btc-={btc_to_sell:.8f} | "
                    f"usdt+={usdt_received:.2f}"
                )
                return True, pnl_usdt

            return False, 0.0

        quantity = round(order_amount_usdt / price, 6)

        order = client.create_order(
            symbol=symbol,
            side=side,
            type="MARKET",
            quantity=quantity
        )

        logger.info(
            f"[REAL ORDER] {side} {symbol} | qty={quantity} | price~={price} | order={order.get('orderId')}"
        )

        pnl_usdt = 0.0
        record_trade(symbol, side, order_amount_usdt, pnl_usdt)
        return True, pnl_usdt

    except BinanceAPIException as e:
        logger.error(f"Binance API error: {e}")
    except Exception as e:
        logger.error(f"place_order error: {e}")

    return False, 0.0

