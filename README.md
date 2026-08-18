# CryptoAI

CryptoAI is a modular multi-asset trading bot project.

## Current Safety Mode

- Mode: LOCAL_PAPER
- Real API keys: Not connected
- Real wallet access: Disabled
- Real orders: Disabled

## Supported Paper Assets

- BTC/USDT
- ETH/USDT
- PAXG/USDT

## Project Structure

- core: configuration, state, and risk management
- exchange: exchange and paper-trading adapters
- strategies: trading strategies
- data: local state and market data
- logs: runtime logs
- backups: local backups
- tests: project tests

## Safety Rule

The project must remain in LOCAL_PAPER mode.
No real API keys, wallets, or real orders are enabled.

## Run

cd /root/CryptoAI
python3 main.py
