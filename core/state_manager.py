"""
مدیریت وضعیت Local Paper Trading.
اطلاعات فقط در فایل JSON محلی ذخیره می‌شود.
"""

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from core.config import CONFIG, DATA_DIR, ensure_project_directories


STATE_FILE = DATA_DIR / "paper_trading_state.json"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def default_state() -> dict[str, Any]:
    """وضعیت اولیه کیف پول آزمایشی."""
    return {
        "mode": CONFIG.trading_mode,
        "created_at": _utc_now(),
        "updated_at": _utc_now(),
        "balances": {
            CONFIG.quote_currency: CONFIG.initial_paper_balance,
        },
        "positions": [],
        "trades": [],
        "daily_pnl": 0.0,
        "emergency_stop": False,
    }


def load_state() -> dict[str, Any]:
    """وضعیت قبلی را می‌خواند یا وضعیت آزمایشی اولیه می‌سازد."""
    ensure_project_directories()

    if not STATE_FILE.exists():
        state = default_state()
        save_state(state)
        return state

    try:
        with STATE_FILE.open("r", encoding="utf-8") as file:
            state = json.load(file)

        if not isinstance(state, dict):
            raise ValueError("State file content must be a JSON object.")

        return state
    except (json.JSONDecodeError, OSError, ValueError) as error:
        raise RuntimeError(
            f"فایل وضعیت محلی قابل خواندن نیست: {STATE_FILE}\n"
            f"جزئیات خطا: {error}\n"
            "برای جلوگیری از از دست رفتن اطلاعات، فایل را خودکار بازنویسی نکردیم."
        ) from error


def save_state(state: dict[str, Any]) -> None:
    """
    ذخیره اتمی: ابتدا در فایل موقت می‌نویسد و سپس جایگزین می‌کند؛
    بنابراین احتمال خراب‌شدن JSON هنگام قطع برنامه کمتر می‌شود.
    """
    ensure_project_directories()
    state["updated_at"] = _utc_now()

    file_descriptor, temp_path = tempfile.mkstemp(
        prefix="paper_state_",
        suffix=".json.tmp",
        dir=DATA_DIR,
        text=True,
    )

    try:
        with os.fdopen(file_descriptor, "w", encoding="utf-8") as file:
            json.dump(state, file, ensure_ascii=False, indent=2)
            file.write("\n")

        os.replace(temp_path, STATE_FILE)
    except OSError as error:
        try:
            os.unlink(temp_path)
        except OSError:
            pass
        raise RuntimeError(f"ذخیره وضعیت محلی ناموفق بود: {error}") from error
