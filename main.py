from exchange.paper_client import PaperClient
from strategies.sample_strategy import SampleStrategy
from core.engine import TradingEngine


def main():
    client = PaperClient(balance=1000.0, start_price=100.0)

    strategy = SampleStrategy(
        ema_fast=9,
        ema_slow=21,
        rsi_period=14,
    )

    engine = TradingEngine(
        client=client,
        strategy=strategy,
        position_risk_pct=0.10,   # 10٪ بالانس برای هر پوزیشن
        withdrawal_threshold=10.0 # هر ~10 دلار سود خالص، برداشت
    )

    engine.run(steps=50)


if __name__ == "__main__":
    main()
