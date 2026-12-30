"""סורק כל השוק: עובר על כל המניות בארה"ב ובוחר את אלה שזזו הכי חריג.
מקור: הסורק הציבורי של TradingView (חינמי, בלי מפתח, לא רשמי). רק המניות שנבחרו עוברות לבדיקה המעמיקה.
מסננים החוצה מניות "זבל" שקל לתמרן: מחיר מתחת ל-3$, שווי חברה מתחת ל-300 מיליון$, מחזור נמוך.
"""
from . import net

MIN_PRICE = 3.0
MIN_CAP = 300_000_000
MIN_VOLUME = 1_000_000
TOP = 10
URL = "https://scanner.tradingview.com/america/scan"
FILTER = [
    {"left": "close", "operation": "greater", "right": MIN_PRICE},
    {"left": "market_cap_basic", "operation": "greater", "right": MIN_CAP},
    {"left": "volume", "operation": "greater", "right": MIN_VOLUME},
    {"left": "type", "operation": "equal", "right": "stock"},
    {"left": "exchange", "operation": "in_range", "right": ["NYSE", "NASDAQ", "AMEX"]},
]
COLS = ["name", "description", "close", "change", "market_cap_basic", "volume"]


def _scan(order):
    d = net.post_json(URL, {"filter": FILTER, "columns": COLS, "options": {"lang": "en"}, "markets": ["america"],
                            "sort": {"sortBy": "change", "sortOrder": order}, "range": [0, 25]})
    out = []
    for row in d.get("data", []):
        v = dict(zip(COLS, row["d"]))
        out.append({"ticker": v["name"].replace(".", "-") if "." in v["name"] else v["name"],
                    "name": (v["description"] or v["name"])[:30], "pct": round(v["change"] or 0, 1),
                    "cap": v["market_cap_basic"]})
    return out, d.get("totalCount", 0)


def movers(skip=()):
    up, total = _scan("desc")
    down, _ = _scan("asc")
    good = [x for x in up + down if x["ticker"] not in skip and abs(x["pct"]) >= 3]
    good.sort(key=lambda x: -abs(x["pct"]))
    seen, res = set(), []
    for x in good:
        if x["ticker"] not in seen:
            seen.add(x["ticker"]); res.append(x)
    return res[:TOP], total
