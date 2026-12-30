"""תיק וירטואלי (כמו /paper-trade): כל "קנה" בהודעת הבוקר נקנה בכסף מדומה,
במחיר הפתיחה של יום המסחר שאחרי ההמלצה, ונסגר אוטומטית בסטופ, ביעד, או אחרי 15 ימי מסחר.
כל עסקה נמדדת גם מול מה שהיה קורה אם היינו שמים את אותו כסף ב-S&P 500 (קרן SPY) באותם ימים.
ככה נדע אם לבוט מגיע כסף אמיתי, בלי לסכן שקל.
"""
import json, os
import config

PATH = os.path.join(config.DATA_DIR, "paper.json")
MAX_OPEN = 8
MAX_DAYS = 15


def _load():
    return json.load(open(PATH)) if os.path.exists(PATH) else {"start_ils": config.PLAY_MONEY_ILS, "open": [], "closed": []}


def _save(p):
    json.dump(p, open(PATH, "w"), ensure_ascii=False, indent=1)


def add_signals(picks, day):
    """picks: [{ticker,name,stop,target,size_pct,source}] מהודעת הבוקר."""
    p = _load()
    have = {x["ticker"] for x in p["open"]}
    for s in picks:
        if len(p["open"]) >= MAX_OPEN or s["ticker"] in have or not s.get("stop") or not s.get("target"):
            continue
        p["open"].append({**s, "signal_day": day, "ils": round(config.PLAY_MONEY_ILS * s["size_pct"] / 100)})
        have.add(s["ticker"])
    _save(p)


def update(hist, spy_rows):
    """מעדכן כניסות ויציאות לפי המחירים היומיים."""
    p = _load()
    spy = {r["date"]: r for r in (spy_rows or [])}
    still = []
    for x in p["open"]:
        rows = hist.get(x["ticker"])
        if not rows:
            still.append(x); continue
        after = [r for r in rows if r["date"] > x["signal_day"]]
        if "entry" not in x:
            if not after:
                still.append(x); continue
            first = after[0]
            x["entry"], x["entry_day"] = round(first["open"], 4), first["date"]
            if first["date"] in spy:
                x["spy_entry"] = spy[first["date"]]["open"]
        held = [r for r in rows if r["date"] >= x["entry_day"]]
        exit_px = why = None
        for i, r in enumerate(held):
            if r["low"] <= x["stop"]:
                exit_px, why = min(x["stop"], r["open"]) if i else x["stop"], "סטופ"  # פתיחה בפער מתחת לסטופ = יציאה גרועה יותר
            elif r["high"] >= x["target"]:
                exit_px, why = x["target"], "יעד"
            elif i + 1 >= MAX_DAYS:
                exit_px, why = r["close"], "זמן"
            if exit_px:
                x["exit"], x["exit_day"], x["why"] = round(exit_px, 4), r["date"], why
                break
        if not exit_px:
            x["last"] = held[-1]["close"] if held else x["entry"]
            still.append(x); continue
        x["pct"] = round((x["exit"] / x["entry"] - 1) * 100 - 0.1, 2)
        x["pnl_ils"] = round(x["ils"] * x["pct"] / 100)
        if x.get("spy_entry") and x["exit_day"] in spy:
            x["spy_pct"] = round((spy[x["exit_day"]]["close"] / x["spy_entry"] - 1) * 100, 2)
        p["closed"].append(x)
    p["open"] = still
    _save(p)


def summary():
    p = _load()
    c = p["closed"]
    L = ["💼 התיק הווירטואלי (כסף מדומה, מחירים אמיתיים):"]
    if not c and not p["open"]:
        return L + ["עוד אין עסקאות. הוא יתחיל לקנות מההמלצות הבאות."]
    if c:
        wins = sum(1 for x in c if x["pct"] > 0)
        pnl = sum(x["pnl_ils"] for x in c)
        spy_pnl = sum(round(x["ils"] * x.get("spy_pct", 0) / 100) for x in c)
        L.append(f"נסגרו {len(c)} עסקאות: {wins} ברווח, {len(c) - wins} בהפסד. סה\"כ {pnl:+,} ₪")
        L.append(f"אותו כסף ב-S&P 500 באותם ימים: {spy_pnl:+,} ₪ → הבוט {'מנצח' if pnl > spy_pnl else 'מפסיד ל'} S&P ב-{abs(pnl - spy_pnl):,} ₪")
        best = max(c, key=lambda x: x["pct"])
        L.append(f"הכי טובה: {best['name']} {best['pct']:+.1f}% · הכי גרועה: {min(c, key=lambda x: x['pct'])['name']} {min(x['pct'] for x in c):+.1f}%")
    if p["open"]:
        parts = []
        for x in p["open"]:
            if x.get("entry") and x.get("last"):
                parts.append(f"{x['name']} {(x['last'] / x['entry'] - 1) * 100:+.1f}%")
            else:
                parts.append(f"{x['name']} (ממתין לפתיחה)")
        L.append("פתוחות עכשיו: " + ", ".join(parts))
    return L
