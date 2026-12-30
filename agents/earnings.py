"""מתי הדוח הרבעוני הבא (כמו /earnings-check): לוח הדוחות של נאסד"ק, חינמי.
ביום דוח מניה יכולה לקפוץ או לצנוח 10% ויותר, אז מזהירים מראש. מרעננים פעם ביום.
"""
import datetime as dt, json, os
from . import net
import config

PATH = os.path.join(config.DATA_DIR, "earnings.json")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"


def _refresh():
    today = dt.date.today()
    cal = {}
    for i in range(0, 10):
        d = today + dt.timedelta(days=i)
        if d.weekday() >= 5:
            continue
        try:
            j = net.get_json(f"https://api.nasdaq.com/api/calendar/earnings?date={d.isoformat()}", ua=UA, min_gap=0.7, timeout=12, retries=0)
            for r in ((j.get("data") or {}).get("rows") or []):
                sym = (r.get("symbol") or "").strip()
                if sym and sym not in cal:
                    cal[sym] = {"date": d.isoformat(), "time": r.get("time", "")}
        except Exception as e:
            print("לוח דוחות:", d, e)
    data = {"fetched": today.isoformat(), "cal": cal}
    json.dump(data, open(PATH, "w"), ensure_ascii=False)
    return data


def _data():
    if os.path.exists(PATH):
        d = json.load(open(PATH))
        if d.get("fetched") == dt.date.today().isoformat():
            return d
    return _refresh()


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
