import os, json, urllib.request, urllib.parse
from datetime import datetime

TOKEN = (os.environ.get("TELEGRAM_TOKEN") or "").strip()
CHAT_ID = (os.environ.get("TELEGRAM_CHAT_ID") or "").strip()

def send(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": msg}).encode()
    req = urllib.request.Request(url, data=data)
    with urllib.request.urlopen(req, timeout=20) as r:
        print("Sent:", r.status)

def get_spot():
    # Live XAUUSD spot - same as MT5
    url = "https://data-asg.goldprice.org/db/XAU/USD"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        j = json.loads(r.read().decode())
    return float(j["items"][0]["curr"])

def get_closes():
    # Use Yahoo for history, but only for RSI + trend
    url = "https://query1.finance.yahoo.com/v8/finance/chart/GC=F?range=1d&interval=15m"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        j = json.loads(r.read().decode())
    return [c for c in j["chart"]["result"][0]["indicators"]["quote"][0]["close"] if c is not None]

print("Bot starting...")
try:
    live = get_spot()
    closes = get_closes()
    # RSI 14
    gains = losses = 0
    for i in range(-14, 0):
        diff = closes[i] - closes[i-1]
        if diff > 0: gains += diff
        else: losses += -diff
    avg_gain, avg_loss = gains/14, losses/14
    rsi = 100 if avg_loss == 0 else 100 - (100/(1 + (avg_gain/avg_loss)))
    # Trend: price vs last 20 candles average
    ema = sum(closes[-20:]) / 20
    # Convert EMA from futures to spot approx: use live price vs trend direction
    trend_up = closes[-1] > ema
    trend_down = closes[-1] < ema
    time_now = datetime.now().strftime('%H:%M UTC')

    print(f"Spot: {live:.2f} RSI: {rsi:.1f} TrendUp: {trend_up}")

    if rsi < 30 and trend_up:
        send(f"🟢 BUY GOLD - CONFIRMED\nPrice (Spot): {live:.2f}\nRSI: {rsi:.1f} + Trend UP\nTime: {time_now}\nSL: {live-15:.2f} TP: {live+30:.2f}")
    elif rsi > 70 and trend_down:
        send(f"🔴 SELL GOLD - CONFIRMED\nPrice (Spot): {live:.2f}\nRSI: {rsi:.1f} + Trend DOWN\nTime: {time_now}\nSL: {live+15:.2f} TP: {live-30:.2f}")
    else:
        send(f"📊 GOLD CHECK - Alive ✅\nPrice (Spot): {live:.2f}\nRSI: {rsi:.1f} Trend Up: {trend_up}\nNo confirmed trade - waiting\nTime: {time_now}")

except Exception as e:
    print(f"Error: {e}")
    send(f"⚠️ Bot error: {e}")
print("Bot finished")
