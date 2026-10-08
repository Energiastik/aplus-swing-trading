# Telegram Stock Market Bot

Runnable polling bot for the stock screener, stock analyzer, market overview, weekly overview, and strategy analyzer.

## Commands

- `/start`
- `/screener`
- `/stock_analyzer NVDA AAPL`
- `/strategy_analyzer NVDA`
- `/strategy NVDA`
- `/stock_analyzer_strategy NVDA`
- `/market_overview`
- `/weekly_overview`

## Local Run

```bash
cd telegram-bot
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Fill `.env`, then run:

```bash
set TELEGRAM_BOT_TOKEN=your-token
set OPENAI_API_KEY=your-key
python stock_market_bot.py
```

PowerShell equivalent:

```powershell
$env:TELEGRAM_BOT_TOKEN="your-token"
$env:OPENAI_API_KEY="your-key"
python stock_market_bot.py
```

## Deploy As Always-On Worker

Use any host that supports a persistent background worker, for example Render Worker, Railway Worker, Fly.io machine, VPS, or Docker on a server.

Set these environment variables in the host:

- `TELEGRAM_BOT_TOKEN`
- `OPENAI_API_KEY`

Start command:

```bash
python stock_market_bot.py
```

This bot uses long polling, so do not deploy it as a web server unless you convert it to webhooks.
