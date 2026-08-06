# database.py
import sqlite3
from datetime import datetime

DB_NAME = "trader.db"


def get_connection():
    return sqlite3.connect(DB_NAME)


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS bot_state (
            id INTEGER PRIMARY KEY,
            usdt_balance REAL NOT NULL,
            btc_balance REAL NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            side TEXT NOT NULL,
            price REAL NOT NULL,
            amount REAL NOT NULL,
            fee REAL NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("SELECT COUNT(*) FROM bot_state WHERE id = 1")
    exists = cur.fetchone()[0]

    if exists == 0:
        cur.execute("""
            INSERT INTO bot_state (id, usdt_balance, btc_balance, updated_at)
            VALUES (1, 100.0, 0.0, ?)
        """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),))

    conn.commit()
    conn.close()


def get_bot_state():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT usdt_balance, btc_balance, updated_at
        FROM bot_state
        WHERE id = 1
    """)
    row = cur.fetchone()
    conn.close()

    if row is None:
        init_db()
        return {
            "usdt_balance": 100.0,
            "btc_balance": 0.0,
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

    return {
        "usdt_balance": float(row[0]),
        "btc_balance": float(row[1]),
        "updated_at": row[2]
    }


def update_balance(usdt_balance, btc_balance):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE bot_state
        SET usdt_balance = ?, btc_balance = ?, updated_at = ?
        WHERE id = 1
    """, (
        float(usdt_balance),
        float(btc_balance),
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()


def log_trade(side, price, amount, fee):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO trades (side, price, amount, fee, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (
        side,
        float(price),
        float(amount),
        float(fee),
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()


def get_last_buy_price():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT price
        FROM trades
        WHERE side = 'BUY'
        ORDER BY id DESC
        LIMIT 1
    """)
    row = cur.fetchone()
    conn.close()

    if row is None:
        return 0.0

    return float(row[0])


def get_all_trades():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT id, side, price, amount, fee, created_at
        FROM trades
        ORDER BY id ASC
    """)
    rows = cur.fetchall()
    conn.close()
    return rows
