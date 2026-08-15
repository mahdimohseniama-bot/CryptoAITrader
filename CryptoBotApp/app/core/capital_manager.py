class CapitalManager:
    def __init__(self, base_capital: float):
        self.base_capital = float(base_capital)
        self.locked_profit = 0.0
        self.withdrawable_profit = 0.0

    def snapshot(self):
        total = self.base_capital + self.locked_profit + self.withdrawable_profit
        return {
            "base_capital": self.base_capital,
            "locked_profit": self.locked_profit,
            "withdrawable_profit": self.withdrawable_profit,
            "total": total,
        }

    def register_profit(self, profit: float):
        profit = float(profit)

        locked = profit * 0.5
        withdrawable = profit * 0.5

        self.locked_profit += locked
        self.withdrawable_profit += withdrawable

    def register_loss(self, loss: float):
        loss = float(loss)

        # consume locked profit first
        if loss <= self.locked_profit:
            self.locked_profit -= loss
            return

        loss -= self.locked_profit
        self.locked_profit = 0.0

        # consume withdrawable profit
        if loss <= self.withdrawable_profit:
            self.withdrawable_profit -= loss
            return

        # withdrawable fully consumed, base stays untouched
        self.withdrawable_profit = 0.0
