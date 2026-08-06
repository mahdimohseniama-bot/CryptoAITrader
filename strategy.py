# strategy.py
import random

def get_signal(data=None):
    """
    منطق موقت استراتژی: 
    در نسخه‌های بعد اندیکاتورهای RSI و EMA اینجا اضافه می‌شوند.
    """
    signals = ["BUY", "SELL", "HOLD"]
    # فعلاً برای تست بیشتر روی HOLD می‌ماند
    return random.choice(["HOLD", "HOLD", "HOLD", "BUY", "SELL"])

