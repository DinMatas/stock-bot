"""הדמיה של עסקה 10,000 פעמים על ההיסטוריה של המניה (כמו /simulate-trade).
איך: לוקחים את התזוזות היומיות של השנה האחרונה, חותכים לחתיכות של 5 ימים, מערבבים,
ומריצים את העסקה על כל גרסה. מנטרלים את המגמה (שלא "נשקר" לטובה), מוסיפים עלות קטנה,
ואם באותו יום גם הסטופ וגם היעד נגעו - סופרים הפסד. לא יודע לצפות חדשות או קריסות.
"""
import math, random

N = 10_000
BLOCK = 5
COST = 0.001  # עמלה + פער קנייה/מכירה, בערך


def run(rows, entry, stop, target, days=10, n=N, seed=7):
    if not rows or len(rows) < 60 or not (stop < entry < target):
        return None
    rows = rows[-250:]
    days_data = []
    for a, b in zip(rows, rows[1:]):
        if a["close"] and b["close"]:
            days_data.append((math.log(b["close"] / a["close"]),
                              math.log(max(b.get("high") or b["close"], b["close"]) / a["close"]),
                              math.log(min(b.get("low") or b["close"], b["close"]) / a["close"])))
    if len(days_data) < 40:
        return None
    mean = sum(d[0] for d in days_data) / len(days_data)  # מנטרלים מגמה
    days_data = [(c - mean, h - mean, l - mean) for c, h, l in days_data]
    rnd = random.Random(seed)
    starts = range(len(days_data) - BLOCK)
    win = loss = 0
    final = 0.0
    ls, lt = math.log(stop / entry), math.log(target / entry)
    for _ in range(n):
        pos, t, res = 0.0, 0, None
        while t < days and res is None:
            s = rnd.choice(starts)
            for c, h, l in days_data[s:s + BLOCK]:
                hi, lo = pos + h, pos + l
                if lo <= ls:
                    res = "loss"
                elif hi >= lt:
                    res = "win"
                pos += c
                t += 1
                if res or t >= days:
                    break
        if res == "win":
            win += 1; final += (target / entry - 1) - COST
        elif res == "loss":
            loss += 1; final += (stop / entry - 1) - COST
        else:
            final += math.exp(pos) - 1 - COST
    return {"n": n, "days": days, "win_pct": round(100 * win / n), "loss_pct": round(100 * loss / n),
            "none_pct": round(100 * (n - win - loss) / n), "avg_pct": round(100 * final / n, 2)}


def line(sim):
    if not sim:
        return ""
    return (f"🎲 הדמיה של 10,000 פעמים: ליעד לפני הסטופ ב-{sim['win_pct']}%, לסטופ ב-{sim['loss_pct']}%, "
            f"בלי הכרעה תוך {sim['days']} ימים ב-{sim['none_pct']}% · בממוצע {sim['avg_pct']:+.1f}% לעסקה")
