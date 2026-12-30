"""מתי הדוח הרבעוני הבא (כמו /earnings-check): מהסורק הציבורי של TradingView, חינמי.
ביום דוח מניה יכולה לקפוץ או לצנוח 10% ויותר, אז מזהירים מראש. מרעננים פעם ביום.
"""
import datetime as dt, json, os
from . import net
import config

PATH = os.path.join(config.DATA_DIR, "earnings.json")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"


def _refresh():
    """כל החברות האמריקאיות שיש להן דוח ב-10 הימים הקרובים (מהסורק של TradingView)."""
    import time
    today = dt.date.today()
    now = time.time()
    d = net.post_json("https://scanner.tradingview.com/america/scan", {
        "filter": [{"left": "earnings_release_next_date", "operation": "in_range", "right": [now - 86400, now + 10 * 86400]},
                   {"left": "type", "operation": "equal", "right": "stock"}],
        "columns": ["name", "earnings_release_next_date"], "markets": ["america"], "range": [0, 3000]})
    cal = {}
    for row in d.get("data", []):
        sym, ts = row["d"]
        if sym and ts:
            cal[sym.replace(".", "-")] = {"date": dt.datetime.utcfromtimestamp(ts).date().isoformat(), "time": ""}
    data = {"fetched": today.isoformat(), "cal": cal}
    json.dump(data, open(PATH, "w"), ensure_ascii=False)
    return data


def _data():
    if os.path.exists(PATH):
        d = json.load(open(PATH))
        if d.get("fetched") == dt.date.today().isoformat() and d.get("cal"):
            return d
    try:
        return _refresh()
    except Exception as e:
        print("לוח דוחות נכשל:", e)
        return {"cal": {}}


def next_report(ticker):
    try:
        return _data()["cal"].get(ticker)
    except Exception:
        return None


def warn(ticker):
    e = next_report(ticker)
    if not e:
        return ""
    d = dt.date.fromisoformat(e["date"])
    days = (d - dt.date.today()).days
    when = "היום" if days == 0 else "מחר" if days == 1 else f"ב-{d:%d/%m}"
    return f"⚠️ דוח רבעוני {when}: המחיר יכול לקפוץ חזק לשני הכיוונים"
