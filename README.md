# Pocket Option Telegram Signal Forwarder

A **signal-only** starter project. TradingView calculates EMA/RSI/MACD setups and sends a webhook to this small server; the server forwards the alert to Telegram. It does not log in to Pocket Option, read Pocket Option's internal quotes, or place trades.

## Important limitations

- The TradingView chart feed may differ from Pocket Option's quote, especially for OTC symbols. Never assume the alert price is executable on Pocket Option.
- This strategy is a basic trend-confirmation example, not a proven profitable system. It can produce losing signals and false positives.
- Pocket Option's public offer says it may cancel/revise trades performed with unauthorized bot software. This project does not execute trades, but check current platform terms and use its official signal feature if you need platform-integrated alerts.
- Test with a demo account and record a meaningful sample before considering any live use. No martingale or recovery staking is included.

## 1. Create a Telegram bot

1. In Telegram, open **@BotFather**.
2. Send `/newbot`, follow the prompts, and copy the bot token.
3. Open your new bot and send `/start` after the server is running.
4. Keep the token private. Anyone with it can control your bot.

## 2. Run the server

Use Python 3.10+ on a computer or hosting service with a public HTTPS URL.

```bash
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows PowerShell:
# .venv\\Scripts\\Activate.ps1

pip install -r requirements.txt

# macOS/Linux:
export TELEGRAM_BOT_TOKEN="YOUR_BOT_TOKEN"
export WEBHOOK_SECRET="use-a-long-random-secret"
python main.py

# Windows PowerShell:
# $env:TELEGRAM_BOT_TOKEN="YOUR_BOT_TOKEN"
# $env:WEBHOOK_SECRET="use-a-long-random-secret"
# python main.py
```

The server listens on port 8080. Deploy it behind HTTPS on a host you control. Do not expose the webhook over plain HTTP on the public internet. Set the environment variables in your hosting provider's secret manager, not in source code.

Your webhook URL will be:

`https://YOUR-HOST/webhook/YOUR_WEBHOOK_SECRET`

## 3. Configure TradingView

1. Open a chart for the instrument you want to monitor.
2. Add `PO Telegram Signal Alerts (EMA + RSI + MACD)` from the supplied `signal_strategy.pine` (Pine Editor → Add to chart).
3. Create an alert and select **Any alert() function call**.
4. Enable **Webhook URL** and paste the HTTPS webhook URL above.
5. Save the alert. Keep the chart symbol and timeframe aligned with the instrument/timeframe you intend to review.

The Pine script sends a signal only after a candle closes. Defaults are EMA 9/21, RSI 14 (CALL >= 55, PUT <= 45), and MACD 12/26/9.

## 4. Telegram commands

- `/start` — subscribe to alerts
- `/stop` — pause alerts
- `/status` — check subscription
- `/help` — setup reminder

## 5. Before relying on it

- Confirm TradingView has a suitable data feed for the exact instrument.
- Compare TradingView candles with Pocket Option demo quotes; OTC feeds may not match.
- Forward-test across different market conditions and log every alert, expiry, payout, and outcome.
- Avoid trading around major news or during illiquid conditions unless you have tested those conditions.
- Do not share your Pocket Option password, session cookie, or Telegram token with anyone.

This is educational software, not financial advice or a recommendation to trade.
