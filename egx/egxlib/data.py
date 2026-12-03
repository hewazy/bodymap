"""Daily bars from Yahoo Finance's chart endpoint, cached per ticker, plus
the EGX session clock.

Yahoo serves EGX stocks as <TICKER>.CA with DAILY bars only: asking for
5-minute or 1-minute bars returns one bar a day. So this system is built
for swing trading and investing on daily closes, not intraday scalping.
Yahoo is free, unofficial and can lag; the broker's screen is the truth.
"""
import datetime as dt
import gzip
import json
import os
import urllib.parse

from . import common, universe

HOSTS = ("query2.finance.yahoo.com", "query1.finance.yahoo.com")

OPEN = dt.time(10, 0)
CLOSE = dt.time(14, 30)
TRADING_WEEKDAYS = {6, 0, 1, 2, 3}  # Sun..Thu (Mon=0)


def session_state(now=None, holidays=()):
    """('open'|'pre'|'closed', text) for the EGX regular session."""
    now = now or common.now_cairo()
    d = now.date()
    if now.weekday() not in TRADING_WEEKDAYS:
        return "closed", "السوق مقفول (عطلة نهاية الأسبوع: الجمعة والسبت)"
    if d.isoformat() in set(holidays or ()):
        return "closed", "السوق مقفول (إجازة رسمية في الإعدادات)"
    t = now.time()
    if t < OPEN:
        return "pre", "قبل الجلسة: الجلسة تبدأ 10:00 بتوقيت القاهرة"
    if t < CLOSE:
        return "open", "الجلسة مفتوحة حتى 14:30 بتوقيت القاهرة"
    return "closed", "الجلسة انتهت 14:30 بتوقيت القاهرة"


def _parse_chart(raw):
    res = raw["chart"]["result"][0]
    meta = res.get("meta", {})
    ts = res.get("timestamp") or []
    q = (res.get("indicators", {}).get("quote") or [{}])[0]
    out = {"d": [], "o": [], "h": [], "l": [], "c": [], "v": []}
    seen = {}
    for i, t in enumerate(ts):
        c = (q.get("close") or [None] * len(ts))[i]
        if c is None:
            continue
        day = common.to_cairo(t).date().isoformat()
        row = (
            q.get("open", [None])[i] if q.get("open") else c,
            q.get("high", [None])[i] if q.get("high") else c,
            q.get("low", [None])[i] if q.get("low") else c,
            c,
            (q.get("volume") or [0] * len(ts))[i] or 0,
        )
        row = tuple(c if x is None else x for x in row[:4]) + (row[4],)
        if day in seen:  # Yahoo sometimes repeats today's live bar
            j = seen[day]
            for k, key in enumerate("ohlcv"):
                out[key][j] = row[k]
            continue
        seen[day] = len(out["d"])
        out["d"].append(day)
        for k, key in enumerate("ohlcv"):
            out[key].append(row[k])
    for key in "ohlc":
        out[key] = [round(x, 4) for x in out[key]]
    out["v"] = [int(x) for x in out["v"]]
    return {
        "symbol": meta.get("symbol"),
        "name_en": meta.get("longName") or meta.get("shortName") or "",
        "currency": meta.get("currency"),
        # NOTE: for EGX stocks Yahoo's regularMarketPrice is often stale and
        # wrong (e.g. 32.77 while every daily bar says ~132). Never use it for
        # a stock; prices come from the bars only.
        "price": meta.get("regularMarketPrice"),
        "price_time": meta.get("regularMarketTime"),
        "prev_close": meta.get("chartPreviousClose"),
        "chg_pct": meta.get("regularMarketChangePercent"),
        "bars": out,
    }


def fetch(ticker, rng="2y"):
    sym = universe.yahoo_symbol(ticker)
    path = "/v8/finance/chart/%s?range=%s&interval=1d&includePrePost=false" % (
        urllib.parse.quote(sym), rng)
    last = None
    for host in HOSTS:
        try:
            raw = json.loads(common.http_get("https://" + host + path))
            if raw.get("chart", {}).get("error"):
                raise ValueError(str(raw["chart"]["error"]))
            out = _parse_chart(raw)
            out["ticker"] = ticker
            out["fetched"] = common.now_cairo().isoformat(timespec="minutes")
            return out
        except Exception as e:  # try the other host
            last = e
    raise RuntimeError("%s: %s" % (ticker, last))


def bars_path(ticker):
    safe = ticker.replace("^", "_")
    return os.path.join(common.BARS_DIR, safe + ".json.gz")


def save(rec):
    common.ensure_dir(common.BARS_DIR)
    path = bars_path(rec["ticker"])
    with gzip.open(path + ".tmp", "wt", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".tmp", path)


def load(ticker):
    try:
        with gzip.open(bars_path(ticker), "rt", encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return None


def load_all(tickers):
    out = {}
    for t in tickers:
        r = load(t)
        if r and r["bars"]["c"]:
            out[t] = r
    return out


def update(tickers, rng="2y", progress=None):
    """Fetch every ticker. Returns (ok, failed[list of (ticker, reason)])."""
    ok, failed = 0, []
    for i, t in enumerate(tickers, 1):
        try:
            rec = fetch(t, rng)
            if len(rec["bars"]["c"]) < 5 and not t.startswith("^"):
                failed.append((t, "under 5 bars"))
                continue
            save(rec)
            ok += 1
        except Exception as e:
            failed.append((t, str(e)[:80]))
        if progress and i % 20 == 0:
            progress(i, len(tickers))
    return ok, failed
