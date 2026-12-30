"""מדפיס את המועמדות ל"ויכוח" של הבוקר: עד 5 מניות עם האיתות הכי חזק (קנה/מכור),
עם כל מה שהבוט יודע עליהן. משמש את המשימה המתוזמנת שמריצה את הוויכוח.
הפעלה: python3 candidates.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import advisor, config

d = json.load(open(os.path.join(config.DATA_DIR, "latest.json")))
planned = advisor.plan(d["results"])
# דין לא מחזיק מניות "זרות", אז "מכור" רלוונטי רק למניות מרשימת המעקב שלו. קודם כל הזדמנויות קנייה.
ok = [p for p in planned if p["price"].get("price")]
buys = sorted([p for p in ok if p["short"]["action"] == "buy"], key=lambda p: (-p["confidence"], -abs(p["score"])))
sells = sorted([p for p in ok if p["short"]["action"] == "sell" and p["ticker"] in config.WATCHLIST],
               key=lambda p: (-p["confidence"], -abs(p["score"])))
cands = buys[:4] + sells[:1]
x = {}
xp = os.path.join(config.DATA_DIR, "x_sentiment.json")
if os.path.exists(xp):
    x = json.load(open(xp)).get("tickers", {})
out = []
for p in cands[:5]:
    act = p["short"]["action"]
    out.append({
        "ticker": p["ticker"], "name": p["name"], "bot_says": act, "bot_confidence": p["confidence"],
        "price": p["price"], "signals": [s["text"] for s in p["signals"][:8]],
        "headlines": [h["title"] for h in p.get("headlines", [])[:6]],
        "company": {k: v for k, v in (p.get("fund") or {}).items() if k not in ("ok", "fetched")},
        "twitter": x.get(p["ticker"]), "risk_default": (p.get("risk") or {}).get(act),
        "long_term": p["long"], "earnings_next": p.get("earnings"),
        "congress": [s["text"] for s in p["signals"] if s.get("agent") == "קונגרס"],
    })
print(json.dumps({"data_time": d["run_time"], "market": [s["text"] for s in d["macro"].get("signals", [])],
                  "candidates": out}, ensure_ascii=False, indent=1))
