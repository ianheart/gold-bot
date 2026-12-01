import os, json, urllib.request, urllib.parse, csv, io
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
    # Live XAUUSD spot - no Yahoo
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
            print(f"spot {url} failed: {e}")
            continue
    raise Exception("All spot sources failed")

def get_closes():
    # Daily closes from Stooq - no Yahoo, no block
    url = "https://stooq.com/q/d/l/?s=xauusd&d1=20251101&d2=20261231&i=d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        text = r.read().decode()
    reader = csv.DictReader(io.StringIO(text))
    closes = [float(row["Close"]) for row in reader if row["Close"] != "N/D"]
    return closes

print("Bot starting...")
try:
    live = get_spot()
    closes = get_closes()
    gains = losses = 0
    for i in range(-14, 0):
        diff = closes[i] - closes[i-1]
        if diff > 0: gains += diff
        else: losses += -diff
    avg_gain, avg_loss = gains/14, losses/14
    rsi = 100 if avg_loss == 0 else 100 - (100/(1 + (avg_gain/avg_loss)))
    ema = sum(closes[-20:]) / 20
    trend_up = live > ema
    trend_down = live < ema
    time_now = datetime.now().strftime('%H:%M UTC')
    print(f"Spot: {live:.2f} RSI: {rsi:.1f} TrendUp: {trend_up}")

    if rsi < 30 and trend_up:
        send(f"🟢 BUY GOLD - CONFIRMED\nPrice (Spot): {live:.2f}\nRSI Daily: {rsi:.1f} + Trend UP\nTime: {time_now}\nSL: {live-15:.2f} TP: {live+30:.2f}")
    elif rsi > 70 and trend_down:
        send(f"🔴 SELL GOLD - CONFIRMED\nPrice (Spot): {live:.2f}\nRSI Daily: {rsi:.1f} + Trend DOWN\nTime: {time_now}\nSL: {live+15:.2f} TP: {live-30:.2f}")
    else:
        send(f"📊 GOLD CHECK - Alive ✅\nPrice (Spot): {live:.2f}\nRSI Daily: {rsi:.1f} Trend Up: {trend_up}\nNo confirmed trade - waiting\nTime: {time_now}")

except Exception as e:
    print(f"Error: {e}")
    send(f"⚠️ Bot error: {e}")
print("Bot finished")
