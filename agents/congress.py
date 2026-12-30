"""מה חברי הקונגרס קונים (כמו /politician-trades).
מקור: אתר הגילוי הנאות הרשמי של בית הנבחרים (disclosures-clerk.house.gov), חינמי.
חברי קונגרס חייבים לדווח על קניות ומכירות של מניות תוך 45 יום, והסכומים מדווחים בטווחים.
כלומר זה מה ש"דווח עכשיו", לא מה שקונים היום. הסנאט חוסם כלים אוטומטיים, אז רק בית הנבחרים.
"""
import datetime as dt, io, json, os, re, zipfile
import xml.etree.ElementTree as ET
from . import net
import config

PATH = os.path.join(config.DATA_DIR, "congress.json")
BASE = "https://disclosures-clerk.house.gov/public_disc"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36"
TX = re.compile(r"\(([A-Z][A-Z.]{0,5})\)\s*(?:\[(\w{2})\])?[^$]{0,80}?\b(P|S|S \(partial\)|E)\s+(\d{2}/\d{2}/\d{4})\s+(\d{2}/\d{2}/\d{4})\s+\$([\d,]+)", re.S)
MAX_NEW = 25


def _load():
    return json.load(open(PATH)) if os.path.exists(PATH) else {"done": [], "trades": [], "checked": ""}


def refresh():
    db = _load()
    today = dt.date.today()
    if db.get("checked") == today.isoformat():
        return db
    from pypdf import PdfReader
    filings = []
    for year in {today.year, (today - dt.timedelta(days=45)).year}:
        z = zipfile.ZipFile(io.BytesIO(net.get_bytes(f"{BASE}/financial-pdfs/{year}FD.zip", ua=UA)))
        xmlname = next(n for n in z.namelist() if n.endswith(".xml"))
        for m in ET.fromstring(z.read(xmlname)).iter("Member"):
            if (m.findtext("FilingType") or "") != "P":
                continue
            try:
                fdate = dt.datetime.strptime(m.findtext("FilingDate"), "%m/%d/%Y").date()
            except Exception:
                continue
            if (today - fdate).days > 45:
                continue
            filings.append({"doc": m.findtext("DocID"), "year": year, "filed": fdate.isoformat(),
                            "who": f"{m.findtext('First') or ''} {m.findtext('Last') or ''}".strip(),
                            "state": m.findtext("StateDst") or ""})
    done = set(db["done"])
    new = [f for f in sorted(filings, key=lambda f: f["filed"], reverse=True) if f["doc"] not in done][:MAX_NEW]
    for f in new:
        done.add(f["doc"])
        if not f["doc"].startswith("2"):  # דיווחים סרוקים (תמונה), אי אפשר לקרוא אוטומטית
            continue
        url = f"{BASE}/ptr-pdfs/{f['year']}/{f['doc']}.pdf"
        try:
            text = " ".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(net.get_bytes(url, ua=UA))).pages)
        except Exception as e:
            print("קונגרס: לא הצלחתי לקרוא", f["doc"], e)
            continue
        text = re.sub(r"\s+", " ", text)
        for t in TX.finditer(text):
            if t.group(2) not in (None, "ST"):
                continue  # רק מניות רגילות, לא אופציות
            kind = "buy" if t.group(3) == "P" else "sell" if t.group(3).startswith("S") else None
            if not kind:
                continue
            db["trades"].append({"ticker": t.group(1), "kind": kind, "who": f["who"], "state": f["state"],
                                 "traded": t.group(4), "filed": f["filed"], "min_usd": int(t.group(6).replace(",", "")),
                                 "link": url})
    cutoff = (today - dt.timedelta(days=60)).isoformat()
    uniq = {}
    for t in db["trades"]:
        if t["filed"] >= cutoff:
            uniq[(t["ticker"], t["kind"], t["who"], t["traded"], t["min_usd"])] = t
    db["trades"] = list(uniq.values())
    db["done"] = sorted(done)[-3000:]
    db["checked"] = today.isoformat()
    json.dump(db, open(PATH, "w"), ensure_ascii=False, indent=1)
    return db


def for_ticker(ticker, days=45):
    db = _load()
    cut = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    xs = [t for t in db["trades"] if t["ticker"] == ticker and t["filed"] >= cut]
    buyers = {t["who"] for t in xs if t["kind"] == "buy"}
    sellers = {t["who"] for t in xs if t["kind"] == "sell"}
    out = {"ok": True, "score": 0.0, "signals": [], "alert": False, "data": {"buyers": len(buyers), "sellers": len(sellers)}}
    if buyers:
        link = next(t["link"] for t in xs if t["kind"] == "buy")
        out["signals"].append({"text": ("חבר קונגרס אחד דיווח שקנה אותה" if len(buyers) == 1 else f"{len(buyers)} חברי קונגרס דיווחו שקנו אותה") + " ב-45 הימים האחרונים", "weight": 0.3 if len(buyers) == 1 else 0.6, "source": link})
    if len(sellers) >= 2:
        link = next(t["link"] for t in xs if t["kind"] == "sell")
        out["signals"].append({"text": f"{len(sellers)} חברי קונגרס דיווחו שמכרו אותה", "weight": -0.3, "source": link})
    out["score"] = sum(s["weight"] for s in out["signals"])
    return out


def top_buys(days=14, n=3):
    """המניות שהכי הרבה חברי קונגרס דיווחו שקנו לאחרונה."""
    db = _load()
    cut = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    agg = {}
    for t in db["trades"]:
        if t["kind"] == "buy" and t["filed"] >= cut:
            a = agg.setdefault(t["ticker"], {"who": set(), "usd": 0})
            a["who"].add(t["who"]); a["usd"] += t["min_usd"]
    ranked = sorted(agg.items(), key=lambda kv: (-len(kv[1]["who"]), -kv[1]["usd"]))[:n]
    return [(k, len(v["who"]), v["usd"], sorted(v["who"])[0]) for k, v in ranked]
