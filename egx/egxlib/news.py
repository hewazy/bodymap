"""Arabic market news from Google News RSS (Egypt edition), per company and
for the market as a whole. Headlines are leads, not facts: open the story
before acting on it. Each item is shown once (state in data/news_seen.json).
"""
import datetime as dt
import email.utils
import os
import re
import urllib.parse
import xml.etree.ElementTree as ET

from . import common, universe

GN = "https://news.google.com/rss/search?q=%s&hl=ar&gl=EG&ceid=EG:ar"
MARKET_QUERIES = ["البورصة المصرية", "EGX30", "البنك المركزي المصري الفائدة", "سعر الدولار في مصر"]

TAGS = [
    ("نتائج أعمال", r"أرباح|خسائر|نتائج أعمال|القوائم المالية|صافي الربح|إيرادات"),
    ("توزيعات", r"توزيع(ات)? (نقدي|كوبون)|كوبون|توزيعات|أسهم مجانية|منحة"),
    ("استحواذ/صفقة", r"استحواذ|اندماج|صفقة|عرض شراء|بيع حصة|شراء حصة"),
    ("زيادة رأس المال", r"زيادة رأس(ال)? ?مال|اكتتاب|طرح"),
    ("إدارة", r"رئيس(ا)? (مجلس|تنفيذي)|استقالة|تعيين|العضو المنتدب"),
    ("رقابة/قانون", r"الرقابة المالية|إيقاف|شطب|غرامة|تحقيق|قضية|حكم"),
    ("اقتصاد كلي", r"الفائدة|التضخم|البنك المركزي|الدولار|الجنيه|صندوق النقد"),
    ("توصية/تقييم", r"توصية|القيمة العادلة|سعر مستهدف|ترفع|تخفض تقييم"),
]


ALIASES = {
    "COMI": ["CIB", "التجاري الدولي"], "HRHO": ["هيرميس", "EFG"], "EFIH": ["إي فاينانس", "اي فاينانس"],
    "ETEL": ["المصرية للاتصالات", "WE"], "TMGH": ["طلعت مصطفى"], "SWDY": ["السويدي إليكتريك", "السويدي اليكتريك", "السويدي للكابلات"],
    "MFPC": ["موبكو"], "ABUK": ["أبوقير للأسمدة", "ابوقير للأسمدة"], "FWRY": ["فوري"],
    "OCDI": ["سوديك"], "PHDC": ["بالم هيلز"], "EAST": ["الشرقية للدخان", "إيسترن"],
    "EFID": ["إيديتا", "ايديتا"], "JUFO": ["جهينة"], "CCAP": ["القلعة"], "BTFH": ["بلتون"],
    "ORHD": ["أوراسكوم للتنمية"], "EMFD": ["إعمار مصر"], "ISPH": ["ابن سينا"], "CLHO": ["كليوباترا"],
}


def _keys(ticker):
    """Words a headline must contain to count as news about this company."""
    name = universe.name_ar(ticker, "")
    keys = list(ALIASES.get(ticker, []))
    if name and name != ticker:
        keys += re.findall(r"\(([^)]+)\)", name)
        words = re.sub(r"\s*\(.*?\)", "", name).split()
        keys.append(" ".join(words[:2]) if len(words) > 1 else words[0])
    return [k for k in keys if k] or [ticker]


def _query_for(ticker):
    keys = _keys(ticker)
    return " OR ".join('"%s"' % k for k in keys[:3])


NOISE = re.compile(r"كأس|دوري|مباراة|يفوز|يهزم|منتخب|هداف|الدرجة الثانية|لاعب")


def relevant(ticker, title):
    if NOISE.search(title):
        return False
    t = title.replace("أ", "ا").replace("إ", "ا")
    return any(k.replace("أ", "ا").replace("إ", "ا") in t for k in _keys(ticker))


def _parse(xml_bytes):
    root = ET.fromstring(xml_bytes)
    out = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        src = (it.findtext("source") or "").strip()
        if src and title.endswith(" - " + src):
            title = title[: -len(src) - 3]
        try:
            when = email.utils.parsedate_to_datetime(it.findtext("pubDate"))
        except Exception:
            continue
        out.append({"title": title, "source": src, "link": it.findtext("link") or "",
                    "time": when.astimezone(common.CAIRO).isoformat(timespec="minutes") if common.CAIRO else when.isoformat(),
                    "ts": when.timestamp()})
    return out


def tag(title):
    return [name for name, pat in TAGS if re.search(pat, title)]


def fetch(query, days=3):
    url = GN % urllib.parse.quote(query + " when:%dd" % days)
    return _parse(common.http_get(url, pause=0.4))


def _key(item):
    return re.sub(r"\W+", "", item["title"])[:80]


def collect(tickers, days=3, market=True, per_ticker=8):
    """Returns {"market": [...], "stocks": {ticker: [...]}} newest first."""
    out = {"market": [], "stocks": {}, "errors": []}
    if market:
        seen = set()
        for q in MARKET_QUERIES:
            try:
                for it in fetch(q, days):
                    k = _key(it)
                    if k not in seen:
                        seen.add(k)
                        it["tags"] = tag(it["title"])
                        out["market"].append(it)
            except Exception as e:
                out["errors"].append("%s: %s" % (q, str(e)[:60]))
        out["market"].sort(key=lambda x: -x["ts"])
        out["market"] = out["market"][:40]
    for t in tickers:
        try:
            items = fetch(_query_for(t), days)
        except Exception as e:
            out["errors"].append("%s: %s" % (t, str(e)[:60]))
            continue
        uniq, seen = [], set()
        for it in sorted(items, key=lambda x: -x["ts"]):
            k = _key(it)
            if k in seen or not relevant(t, it["title"]):
                continue
            seen.add(k)
            it["tags"] = tag(it["title"])
            uniq.append(it)
        out["stocks"][t] = uniq[:per_ticker]
    return out


def mark_new(collected):
    """Flag items not shown before and remember them (kept 30 days)."""
    path = os.path.join(common.DATA_DIR, "news_seen.json")
    seen = common.read_json(path, {}) or {}
    now = common.now_cairo().timestamp()
    seen = {k: v for k, v in seen.items() if now - v < 30 * 86400}
    n = 0
    for it in collected["market"] + [i for v in collected["stocks"].values() for i in v]:
        k = _key(it)
        it["new"] = k not in seen
        if it["new"]:
            n += 1
            seen[k] = now
    common.write_json(path, seen)
    return n


def age_text(iso):
    try:
        t = dt.datetime.fromisoformat(iso)
        h = (common.now_cairo() - t).total_seconds() / 3600
        return "منذ %d دقيقة" % (h * 60) if h < 1 else "منذ %d ساعة" % h if h < 48 else "منذ %d يوم" % (h / 24)
    except Exception:
        return ""
