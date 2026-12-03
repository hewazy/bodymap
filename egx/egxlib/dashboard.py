"""Builds the self-contained web dashboard: egx/dashboard/template.html with
the data embedded, written to egx/dashboard/index.html (git-ignored, since it
can carry the user's portfolio). No server and no outside scripts: open the
file in any browser."""
import json
import os

from . import analysis, common, data, portfolio, universe
from .indicators import sma

HERE = os.path.join(common.ROOT, "dashboard")
KEEP = 260  # bars per chart (about a year)


def _r(xs, d=3):
    return [None if x is None else round(x, d) for x in xs]


def _chart(bars):
    c = bars["c"]
    s20, s50, s200 = sma(c, 20), sma(c, 50), sma(c, 200)
    k = max(0, len(c) - KEEP)
    return {"d": bars["d"][k:], "o": _r(bars["o"][k:]), "h": _r(bars["h"][k:]), "l": _r(bars["l"][k:]),
            "c": _r(c[k:]), "v": bars["v"][k:], "s20": _r(s20[k:]), "s50": _r(s50[k:]), "s200": _r(s200[k:])}


def _stock(a, rec):
    o = a.get("outlook") or {}
    hist = {}
    for s, h in (a.get("setup_history") or {}).items():
        hist[s] = {k: h.get(k) for k in ("fwd5", "fwd20", "base5", "base20")}
    return {
        "t": a["ticker"], "n": a["name_ar"], "en": a["name_en"], "sec": a["sector"], "date": a["date"],
        "p": a["price"], "chg": a["chg_pct"], "vol": a["volume"], "val": a["value_egp"],
        "aval": a["avg_value_20d"], "ret": a["ret"], "ytd": a["ytd"], "hi52": a["hi52"], "lo52": a["lo52"],
        "rsi": a["rsi"], "macd": a["macd"], "macds": a["macd_signal"], "atr": a["atr"], "atrp": a["atr_pct"],
        "va": a["vol_annual"], "vr": a["volume_ratio"], "s20": a["sma20"], "s50": a["sma50"], "s200": a["sma200"],
        "setups": a["setups"], "hist": hist, "lv": a["levels"], "score": a["score"], "sl": a["score_label"],
        "sp": a["score_parts"], "rs": a.get("rs_rank"), "stale": a.get("stale", False),
        "out": {"h": o.get("horizons"), "bands": o.get("bands"), "paths": o.get("paths"),
                "lb": o.get("lookback_days"), "seed": o.get("seed")} if o else None,
        "chart": _chart(rec["bars"]),
    }


def build(m, cfg, out=None):
    recs = data.load_all(list(m["analyses"]))
    stocks = {t: _stock(a, recs[t]) for t, a in m["analyses"].items() if t in recs}
    hold = {t: h for t, h in portfolio.holdings().items() if h["qty"] > 0}
    pf = portfolio.valuation({t: m["analyses"][t]["price"] for t in hold if t in m["analyses"]},
                             {t: universe.sector(t) for t in hold})
    news = common.read_json(os.path.join(common.DATA_DIR, "news.json"), None)
    alerts = portfolio.load_alerts()
    payload = {
        "built": common.now_cairo().strftime("%Y-%m-%d %H:%M"),
        "date": m["date"], "egx30": m["egx30"],
        "index": {k: v for k, v in (m["index"] or {}).items() if k != "bars"},
        "index_chart": _chart(m["index"]["bars"]) if m.get("index") else None,
        "breadth": m["breadth"], "sectors": m["sectors"], "gainers": m["gainers"], "losers": m["losers"],
        "most_active": m["most_active"], "top_scores": m["top_scores"], "hits": m["hits"],
        "liquid": m["liquid"], "stale": m["stale"], "stocks": stocks,
        "setups": {k: list(v) for k, v in analysis.SETUPS.items()},
        "portfolio": pf, "alerts": alerts, "alert_types": portfolio.ALERT_TYPES,
        "news": news, "watchlist": cfg.get("watchlist", []),
        "config": {k: cfg[k] for k in ("capital_egp", "risk_per_trade_pct", "max_position_pct", "fee_pct")},
    }
    with open(os.path.join(HERE, "template.html"), encoding="utf-8") as fh:
        html = fh.read()
    blob = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = html.replace("/*__EGX_DATA__*/null", blob)
    out = out or os.path.join(HERE, "index.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    return out
