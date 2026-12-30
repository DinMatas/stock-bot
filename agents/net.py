"""עזר לשליפת נתונים מהרשת, עם השהיה מנומסת וזיכרון מטמון קצר."""
import json, time, urllib.request, urllib.error

_last_call = {}


def get(url, ua="MatasStockWatch personal-research", min_gap=0.25, timeout=20, retries=2):
    host = url.split("/")[2]
    for attempt in range(retries + 1):
        gap = time.time() - _last_call.get(host, 0)
        if gap < min_gap:
            time.sleep(min_gap - gap)
        _last_call[host] = time.time()
        headers = {"Accept-Encoding": "identity"}
        if ua:
            headers["User-Agent"] = ua
        if "nasdaq.com" in host:  # נאסד"ק "נתקע" בלי הכותרות של דפדפן רגיל
            headers.update({"Accept": "application/json, text/plain, */*", "Accept-Language": "en-US,en;q=0.9",
                            "Origin": "https://www.nasdaq.com", "Referer": "https://www.nasdaq.com/"})
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < retries:
                time.sleep(2 * (attempt + 1))
                continue
            raise
        except urllib.error.URLError:
            if attempt < retries:
                time.sleep(2)
                continue
            raise


def get_json(url, **kw):
    return json.loads(get(url, **kw))


def get_bytes(url, ua="MatasStockWatch personal-research", timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def post_json(url, body, ua="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120 Safari/537.36", timeout=30):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"User-Agent": ua, "Content-Type": "application/json", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", errors="replace"))
