class SimpleStrategy:
    def decide(self, price):
        if price % 2 == 0:
            return "buy"
        return "hold"
