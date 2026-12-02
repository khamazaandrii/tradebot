# TradeBot — AI markets analyst for Telegram

Telegram bot: honest, AI-generated analysis of crypto (Binance live data) and
stocks (Yahoo Finance live data), powered by Claude. No price predictions, no
profit promises, disclaimers everywhere.

## Setup

1. Create a bot with [@BotFather](https://t.me/BotFather) (`/newbot`) and copy the token.
2. Get an Anthropic API key at <https://console.anthropic.com>.
3. Configure and run:

```bash
cd ~/tradebot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in BOT_TOKEN and ANTHROPIC_API_KEY
python bot.py
```

## Structure

```
bot.py                      entry point: wiring, polling
app/config.py               env config
app/locales.py              all texts (uk / en)
app/keyboards.py            inline keyboards
app/storage.py              in-memory users state (stage 4: real DB)
app/handlers/start.py       /start, /help, /language, language picker
app/handlers/analysis.py    free-text questions -> data -> Claude -> answer
app/services/market_data.py Binance + Yahoo Finance fetchers
app/services/analyst.py     Claude client and analyst prompt
```

## Roadmap

- [x] Stage 1–3: skeleton, market data, Claude analyst
- [ ] Stage 4: SQLite/Postgres — users, limits, free tier persistence
- [ ] Stage 5: WayForPay webhook (needs public HTTPS), subscriptions
- [ ] Stage 6: daily digest cron, /portfolio, referrals
