import os, json, urllib.request, urllib.parse
from datetime import datetime

TOKEN = (os.environ.get("TELEGRAM_TOKEN") or "").strip()
CHAT_ID = (os.environ.get("TELEGRAM_CHAT_ID") or "").strip()

# symbol, yahoo ticker, decimals, SL, TP1, TP2, TP3
SYMBOLS = [
    ("XAUUSD", "XAUUSD=X", 2, 3.0, 2.0, 4.0, 6.0),
    ("USDJPY", "USDJPY=X", 3, 0.25, 0.15, 0.30, 0.45),
    ("GBPJPY", "GBPJPY=X", 3, 0.30, 0.18, 0.36, 0.54),
]

def send(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": msg}).encode()
    req = urllib.request.Request(url, data=data)
    with urllib.request.urlopen(req, timeout=20) as r:
        print("Sent", r.status)

def get_closes(ticker):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(ticker)}?interval=60m&range=10d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        j = json.loads(r.read().decode())
    closes = j["chart"]["result"][0]["indicators"]["quote"][0]["close"]
    closes = [float(c) for c in closes if c is not None]
    if len(closes) < 60:
        raise Exception(f"{ticker} only {len(closes)} H1 closes")
    return closes

def ema(data, period):
    k = 2 / (period + 1)
    e = data[0]
    for price in data[1:]:
        e = price * k + e * (1 - k)
    return e

def rsi(data, period=14):
    gains = losses = 0
    for i in range(-period, 0):
        diff = data[i] - data[i-1]
        if diff > 0:
            gains += diff
        else:
            losses += -diff
    if losses == 0:
        return 100
    rs = (gains/period) / (losses/period)
    return 100 - (100 / (1 + rs))

print("Bot V2 H1 starting...")
time_now = datetime.utcnow().strftime("%H:%M UTC")
signals = []
summary = []

try:
    for name, ticker, dec, sl_d, tp1_d, tp2_d, tp3_d in SYMBOLS:
        try:
            closes = get_closes(ticker)
        except Exception as e:
            summary.append(f"{name}: data error")
            print(name, e)
            continue

        price = closes[-1]
        e20 = ema(closes, 20)
        e50 = ema(closes, 50)
        r = rsi(closes)
        momentum_up = closes[-1] > closes[-2] > closes[-3]
        momentum_down = closes[-1] < closes[-2] < closes[-3]

        fmt = f"{{:.{dec}f}}"
        summary.append(f"{name} {fmt.format(price)} RSI {r:.1f}")

        # HIGH QUALITY BUY: trend up, price above EMA20, RSI healthy, momentum up
        if e20 > e50 and price > e20 and 52 <= r <= 65 and momentum_up:
            msg = (
                f"🟢 BUY {name} - H1 HIGH QUALITY\n\n"
                f"Entry: {fmt.format(price)}\n"
                f"SL: {fmt.format(price-sl_d)}\n"
                f"TP1: {fmt.format(price+tp1_d)}\n"
                f"TP2: {fmt.format(price+tp2_d)}\n"
                f"TP3: {fmt.format(price+tp3_d)}\n\n"
                f"Lot: 0.01 | Risk warning: check Headway price first\n"
                f"RSI: {r:.1f} | EMA20 > EMA50 | Trend UP\n"
                f"At TP1 move SL to Entry\nTime: {time_now}"
            )
            signals.append(msg)

        # HIGH QUALITY SELL
        elif e20 < e50 and price < e20 and 35 <= r <= 48 and momentum_down:
            msg = (
                f"🔴 SELL {name} - H1 HIGH QUALITY\n\n"
                f"Entry: {fmt.format(price)}\n"
                f"SL: {fmt.format(price+sl_d)}\n"
                f"TP1: {fmt.format(price-tp1_d)}\n"
                f"TP2: {fmt.format(price-tp2_d)}\n"
                f"TP3: {fmt.format(price-tp3_d)}\n\n"
                f"Lot: 0.01 | Risk warning: check Headway price first\n"
                f"RSI: {r:.1f} | EMA20 < EMA50 | Trend DOWN\n"
                f"At TP1 move SL to Entry\nTime: {time_now}"
            )
            signals.append(msg)

    if signals:
        # $10 account: send only first signal, do not open 3 trades at once
        send(signals[0] + "\n\n⚠️ $10 account: take ONLY this one trade.")
    else:
        send("🟡 H1 CHECK - No high quality trade\n\n" + "\n".join(summary) + f"\n\nWaiting for confirmation\nTime: {time_now}")

except Exception as e:
    print(f"Error: {e}")
    send(f"Bot error: {e}")

print("Bot finished")
