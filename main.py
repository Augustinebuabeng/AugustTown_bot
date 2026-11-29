import os
import json
import time
import threading
import logging
from pathlib import Path

import requests
from flask import Flask, request, jsonify

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]
DATA_FILE = Path(os.getenv("DATA_FILE", "subscribers.json"))
POLL_SECONDS = 1

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("signal-bot")
app = Flask(__name__)
offset = 0

def load_subscribers():
    try:
        return set(json.loads(DATA_FILE.read_text()))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()

def save_subscribers(chats):
    DATA_FILE.write_text(json.dumps(sorted(chats)))

subscribers = load_subscribers()

def telegram(method, payload):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    response = requests.post(url, json=payload, timeout=20)
    response.raise_for_status()
    return response.json()

def send_message(chat_id, text):
    telegram("sendMessage", {
        "chat_id": chat_id,
        "text": text,
        "disable_web_page_preview": True
    })

def poll_telegram():
    global offset, subscribers
    while True:
        try:
            result = requests.get(
                f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates",
                params={"timeout": 25, "offset": offset},
                timeout=30
            )
            result.raise_for_status()
            for update in result.json().get("result", []):
                offset = update["update_id"] + 1
                message = update.get("message", {})
                chat = message.get("chat", {})
                chat_id = chat.get("id")
                text = message.get("text", "").strip()
                if not chat_id or not text:
                    continue
                if text.startswith("/start"):
                    subscribers.add(chat_id)
                    save_subscribers(subscribers)
                    send_message(chat_id,
                        "You're subscribed to trading alerts.\\n"
                        "Commands: /status, /stop, /help\\n\\n"
                        "Signals are educational indicators, not instructions or guarantees. "
                        "Check the same instrument and candle on your platform before deciding.")
                elif text.startswith("/stop"):
                    subscribers.discard(chat_id)
                    save_subscribers(subscribers)
                    send_message(chat_id, "Alerts paused. Send /start to subscribe again.")
                elif text.startswith("/status"):
                    send_message(chat_id, f"Alert subscription: {'ON' if chat_id in subscribers else 'OFF'}")
                elif text.startswith("/help"):
                    send_message(chat_id,
                        "This bot forwards TradingView indicator alerts.\\n"
                        "Set a TradingView alert using the supplied Pine Script and send its webhook "
                        "to your hosted bot's /webhook/SECRET_URL.\\n"
                        "It does not connect to or execute trades on Pocket Option.")
        except Exception as exc:
            log.warning("Telegram polling issue: %s", exc)
            time.sleep(3)

@app.get("/")
def health():
    return jsonify({"service": "telegram-signal-forwarder", "status": "ok"})

@app.post("/webhook/<secret>")
def receive_signal(secret):
    if secret != WEBHOOK_SECRET:
        return jsonify({"error": "unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    required = ("ticker", "timeframe", "signal", "price")
    if any(k not in data for k in required):
        return jsonify({"error": "expected ticker, timeframe, signal, price"}), 400

    signal = str(data["signal"]).upper()
    if signal not in ("CALL", "PUT"):
        return jsonify({"error": "signal must be CALL or PUT"}), 400

    ticker = str(data["ticker"])[:40]
    timeframe = str(data["timeframe"])[:12]
    price = str(data["price"])[:30]
    reason = str(data.get("reason", "EMA + RSI + MACD confirmation"))[:180]
    candle_time = str(data.get("bar_time", ""))[:40]

    emoji = "🟢" if signal == "CALL" else "🔴"
    message = (
        f"{emoji} {signal} SIGNAL\\n"
        f"Asset: {ticker}\\n"
        f"Chart timeframe: {timeframe}\\n"
        f"Alert price: {price}\\n"
        f"Setup: {reason}\\n"
        f"Candle: {candle_time or 'bar close'}\\n\\n"
        "Confirm the quote and expiry on your own platform. "
        "This is not a guaranteed outcome or a trade instruction."
    )

    delivered = 0
    for chat_id in list(subscribers):
        try:
            send_message(chat_id, message)
            delivered += 1
        except Exception as exc:
            log.warning("Could not message %s: %s", chat_id, exc)

    log.info("Signal %s %s delivered to %d subscribers", ticker, signal, delivered)
    return jsonify({"accepted": True, "delivered": delivered})

if __name__ == "__main__":
    threading.Thread(target=poll_telegram, daemon=True).start()
    port = int(os.getenv("PORT", "8080"))
    app.run(host="0.0.0.0", port=port)
