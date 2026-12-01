import os, json, urllib.request, urllib.parse, io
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
    # Fixed: read Close by position, not by name
    url = "https://stooq.com/q/d/l/?s=xauusd&d1=20251101&d2=20261231&i=d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        text = r.read().decode()
    lines = text.strip().splitlines()
    closes = []
    for line in lines[1:]:  # skip header
