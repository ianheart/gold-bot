import os
import json
import urllib.request
import urllib.parse
from datetime import datetime

TOKEN = (os.environ.get("TELEGRAM_TOKEN") or "").strip()
CHAT_ID = (os.environ.get("TELEGRAM_CHAT_ID") or "").strip()

def send(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": msg}).encode()
    req = urllib.request.Request(url, data=data)
    with urllib.request.urlopen(req, timeout=20) as r:
        print("Sent:", r.status)

def get_closes(symbol):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1d&interval=15m"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        j = json.loads(r.read().decode())
    closes = [c for c in j["chart"]["result"][0]["indicators"]["quote"][0]["close"] if c is not None]
    return closes

print("Bot starting...")
try:
    # Try GC=F first, then XAUUSD=X as backup
    try:
        closes = get_closes("GC=F")
    except Exception:
        closes = get_closes("XAUUSD=X")

    last = closes[-1]
    gains = 0
    losses = 0
    for i in range(-14, 0):
        diff = closes[i] - closes[i-1]
        if diff > 0:
            gains += diff
        else:
            losses += -diff
    avg_gain = gains / 14
    avg_loss = losses / 14
    rsi = 100 if avg_loss == 0 else 100 - (100 / (1 + (avg_gain / avg_loss)))
    time_now = datetime.now().strftime('%H:%M')
    print(f"GOLD: {last:.2f} RSI: {rsi:.1f}")

    if rsi < 30:
        send(f"🟢 BUY GOLD\nPrice: {last:.2f}\nRSI: {rsi:.1f} (Oversold)\nTime: {time_now}")
    elif rsi > 70:
        send(f"🔴 SELL GOLD\nPrice: {last:.2f}\nRSI: {rsi:.1f} (Overbought)\nTime: {time_now}")
    else:
        send(f"📊 GOLD CHECK - Alive ✅\nPrice: {last:.2f}\nRSI: {rsi:.1f} (No trade, waiting)\nTime: {time_now}")

except Exception as e:
    print(f"Error: {e}")
    send(f"⚠️ Bot error: {e}")

print("Bot finished")
