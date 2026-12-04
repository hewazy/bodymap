"""Shared helpers: paths, config, Cairo time, HTTP, JSON files.

Standard library only. Every network call goes through http_get so the
User-Agent, timeouts, retries and polite pauses live in one place.
"""
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.request

try:
    from zoneinfo import ZoneInfo
    CAIRO = ZoneInfo("Africa/Cairo")
except Exception:  # pragma: no cover - tzdata missing
    CAIRO = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # egx/
DATA_DIR = os.environ.get("EGX_DATA_DIR") or os.path.join(ROOT, "data")
# Personal files (portfolio, alerts, config). Priority: EGX_USER_DIR, then a
# private "egx-data" git checkout next to this repo (kept across cloud
# sessions), then egx/user/ (git-ignored, local only).
_SIBLING = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "egx-data")
USER_DIR = os.environ.get("EGX_USER_DIR") or (
    _SIBLING if os.path.isdir(os.path.join(_SIBLING, ".git")) else os.path.join(ROOT, "user"))
BARS_DIR = os.path.join(DATA_DIR, "bars")

UA = "Mozilla/5.0 (compatible; egx-system/1.0)"

DEFAULT_CONFIG = {
    "capital_egp": 100000,
    "risk_per_trade_pct": 1.0,
    "max_position_pct": 20,
    "fee_pct": 0.15,
    "history_range": "2y",
    "min_value_traded_egp": 1000000,
    "watchlist": ["COMI", "TMGH", "ETEL", "EFIH", "FWRY", "ABUK", "SWDY", "HRHO"],
    "holidays": [],
    "news_days": 3,
}


def now_cairo(pinned=None):
    """Current Cairo time, or a pinned 'YYYY-MM-DD HH:MM' for replays/tests."""
    if pinned:
        t = dt.datetime.strptime(pinned, "%Y-%m-%d %H:%M")
        return t.replace(tzinfo=CAIRO) if CAIRO else t
    if CAIRO:
        return dt.datetime.now(CAIRO)
    return dt.datetime.utcnow() + dt.timedelta(hours=2)


def to_cairo(ts):
    """Unix seconds -> aware Cairo datetime."""
    if CAIRO:
        return dt.datetime.fromtimestamp(ts, CAIRO)
    return dt.datetime.utcfromtimestamp(ts) + dt.timedelta(hours=2)


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)
    return path


def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return default
    except json.JSONDecodeError as e:
        raise SystemExit("egx: %s is not valid JSON (%s). Fix or delete it." % (path, e))


def write_json(path, obj):
    ensure_dir(os.path.dirname(path) or ".")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    cfg.update(read_json(os.path.join(USER_DIR, "config.json"), {}) or {})
    return cfg


def http_get(url, timeout=25, tries=3, pause=0.25):
    """GET bytes with a polite pause and a short retry on 429/5xx."""
    last = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
            time.sleep(pause)
            return data
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 404:
                raise
            if e.code == 429 or e.code >= 500:
                time.sleep(2 + 3 * attempt)
                continue
            raise
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = e
            time.sleep(1 + attempt)
    raise last


def fmt_egp(x, dec=2):
    if x is None:
        return "-"
    return ("{:,.%df}" % dec).format(x)


def pct(a, b):
    """Percent change from b to a."""
    if a is None or not b:
        return None
    return (a / b - 1.0) * 100.0
