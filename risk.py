"""מנהל סיכונים: כמה לשים, מתי לצאת בהפסד ומתי לממש רווח.
הכללים פשוטים ושקופים:
- "תנודה רגילה" = הממוצע של התזוזה היומית ב-14 ימי המסחר האחרונים.
- יציאה בהפסד (סטופ) = 2 תנודות רגילות מתחת למחיר. מימוש רווח = 3 תנודות מעל (פי 1.5 מהסיכון).
- גודל: לפי רמת הביטחון, מתוך כסף המשחק, ולעולם לא מעל 8%.
"""
import config


def levels(rows, action="buy"):
    if not rows or len(rows) < 16:
        return None
    closes = [r["close"] for r in rows]
    moves = [abs(closes[i] / closes[i - 1] - 1) for i in range(len(closes) - 14, len(closes))]
    vol = sum(moves) / len(moves)
    price = closes[-1]
    if action == "sell":
        stop, target = price * (1 + 2 * vol), price * (1 - 3 * vol)
    else:
        stop, target = price * (1 - 2 * vol), price * (1 + 3 * vol)
    return {"price": round(price, 2), "vol_pct": round(vol * 100, 1), "stop": round(stop, 2), "target": round(target, 2)}


def size_pct(conf):
    if conf >= 70:
        return 8
    if conf >= 60:
        return 5
    return 3


def line(p, conf, lv):
    """שורה אחת: כמה / סטופ / יעד."""
    if not lv:
        return ""
    pct = size_pct(conf)
    ils = config.PLAY_MONEY_ILS * pct / 100
    return (f"💰 כמה: עד {pct}% מכסף המשחק (~{ils:,.0f} ₪) · 🛑 לצאת אם יורדת ל-{lv['stop']}$ · "
            f"🎯 לממש ב-{lv['target']}$ (מחיר עכשיו {lv['price']}$)")
