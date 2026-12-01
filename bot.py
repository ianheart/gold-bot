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
    for url in ["https://data-asg.goldprice.org/db/XAU/USD", "https://api.gold-api.com/price/XAU"]:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                j = json.loads(r.read().decode())
            if "items" in j:
                return float(j["items"][0]["curr"])
            if "price" in j:
                return float(j["price"])
        except Exception as e:
            print(f"spot failed: {e}")
            continue
    raise Exception("All spot sources failed")
def get_closes():
    url = "https://stooq.com/q/d/l/?s=xauusd&d1=20251101&d2=20261231&i=d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        text = r.read().decode()
    lines = text.strip().splitlines()[1:]
    closes = []
    for line in lines:
        parts = line.split(",")
        if len(parts) >= 5 and parts[4] not in ("N/D", ""):
            closes.append(float(parts[4]))
    print(f"Got {len(closes)} closes")
    return closes
print("Bot starting...")
try:
    live = get_spot()
    closes = get_closes()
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
    ema = sum(closes[-20:]) / 20
    trend_up = live > ema
    time_now = datetime.now().strftime('%H:%M UTC')
    print(f"Spot: {live:.2f} RSI: {rsi:.1f} TrendUp: {trend_up}")
    if rsi < 30 and trend_up:
        msg = f"""🟢 BUY GOLD - CONFIRMED
Price: {live:.2f}
RSI: {rsi:.1f} + Trend UP
Time: {time_now}
SL: {live-15:.2f} TP: {live+30:.2f}"""
        send(msg)
    elif rsi > 70 and not trend_up:
        msg = f"""🔴 SELL GOLD - CONFIRMED
Price: {live:.2f}
RSI: {rsi:.1f} + Trend DOWN
Time: {time_now}
SL: {live+15:.2f} TP: {live-30:.2f}"""
        send(msg)
    else:
        msg = f"""📊 GOLD CHECK - Alive ✅
Price: {live:.2f}
RSI Daily: {rsi:.1f} Trend Up: {trend_up}
No confirmed trade - waiting
Time: {time_now}"""
        send(msg)
except Exception as e:
    print(f"Error: {e}")
    send(f"Bot error: {e}")
print("Bot finished")
