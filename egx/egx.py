#!/usr/bin/env python3
"""EGX system: data, scanner, analysis, outlook, news, portfolio, alerts,
daily brief and a web dashboard for the Egyptian Exchange.

    python3 egx/egx.py update                 # fetch daily bars for every stock + EGX30
    python3 egx/egx.py market                 # market overview
    python3 egx/egx.py scan [--all]           # setups on today's close
    python3 egx/egx.py analyze COMI           # full analysis + outlook
    python3 egx/egx.py plan COMI --stop atr   # position size, stop, targets (EGP)
    python3 egx/egx.py news [COMI ...]        # Arabic headlines
    python3 egx/egx.py portfolio [buy|sell|dividend|deposit|withdraw|history] ...
    python3 egx/egx.py alerts [add|list|remove|check|rearm] ...
    python3 egx/egx.py brief                  # the daily report (writes data/brief.md)
    python3 egx/egx.py dashboard              # builds egx/dashboard/index.html
    python3 egx/egx.py session                # is the market open?

Standard library only. Data: Yahoo Finance daily bars (free, unofficial,
can lag), Google News RSS. Education and tooling, not financial advice.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from egxlib import analysis, common, data, market, news, portfolio, universe  # noqa: E402

DISCLAIMER = "ده تحليل فني وإحصائي لأغراض تعليمية، مش نصيحة استثمارية ولا توقع مضمون."


def p(*a):
    print(*a)


def f(x, d=2, sign=False):
    if x is None:
        return "-"
    return (("{:+,.%df}" if sign else "{:,.%df}") % d).format(x)


def need_data(cfg):
    if not data.load("COMI") and not data.load_all(universe.tickers(cfg)[:3]):
        raise SystemExit("مافيش بيانات لسه. شغّل الأول: python3 egx/egx.py update")


# ---------------------------------------------------------------- commands

def cmd_update(a, cfg):
    ts = universe.tickers(cfg) + [universe.INDEX]
    if a.tickers:
        ts = [t.upper() for t in a.tickers]
    p("تحميل بيانات يومية لـ %d رمز من Yahoo Finance (مدى %s)..." % (len(ts), cfg["history_range"]))
    ok, failed = data.update(ts, cfg["history_range"],
                             progress=lambda i, n: p("  %d من %d" % (i, n)))
    p("تم: %d نجح، %d فشل." % (ok, len(failed)))
    for t, why in failed:
        p("  فشل %s: %s" % (t, why))
    return 0 if ok else 1


def cmd_session(a, cfg):
    now = common.now_cairo(a.now)
    state, text = data.session_state(now, cfg.get("holidays"))
    p("%s  (%s بتوقيت القاهرة)" % (text, now.strftime("%Y-%m-%d %H:%M %a")))
    return 0 if state == "open" else 1


def _market(cfg, sim=False):
    need_data(cfg)
    m = market.run(universe.tickers(cfg), cfg, with_sim=sim)
    if not m:
        raise SystemExit("مافيش بيانات كفاية للتحليل.")
    return m


def cmd_market(a, cfg):
    m = _market(cfg)
    A = m["analyses"]
    ix = m["index"]
    p("السوق المصري — بيانات إغلاق %s (Yahoo Finance، يومي، مجاني وغير رسمي)" % m["date"])
    if m["egx30"]:
        p("EGX30 الرسمي: %s نقطة (%s%%)" % (f(m["egx30"]["price"]), f(m["egx30"]["chg_pct"], sign=True)))
    if ix:
        trend = "فوق" if ix["above_sma200"] else "تحت"
        p("المؤشر المحسوب (أكبر 30 سهم سيولة، أوزان متساوية): اليوم %s%%  أسبوع %s%%  شهر %s%%  من أول السنة %s%%  — %s متوسط 200 يوم، RSI %.0f" % (
            f(ix["chg_pct"], sign=True), f(ix["ret"]["1w"], sign=True),
            f(ix["ret"]["1m"], sign=True), f(ix["ytd"], sign=True), trend, ix["rsi"] or 0))
    b = m["breadth"]
    p("الاتساع: %d صاعد / %d هابط / %d ثابت من %d سهم. فوق متوسط 50 يوم: %s%%، فوق 200 يوم: %s%%. قيمة التداول: %s جنيه" % (
        b["advancing"], b["declining"], b["unchanged"], b["stocks"], b["above_sma50_pct"],
        b["above_sma200_pct"], f(b["total_value_egp"], 0)))
    p("\nالقطاعات (وسيط تغير اليوم / وسيط الشهر):")
    for s in m["sectors"]:
        p("  %-22s %7s%%  %7s%%   (%d سهم)" % (s["sector"], f(s["chg_median"], sign=True),
                                             f(s["m1_median"], sign=True), s["stocks"]))
    for title, key in (("أعلى صعودًا (أسهم سائلة)", "gainers"), ("أعلى هبوطًا", "losers"),
                       ("الأعلى قيمة تداول", "most_active"), ("أعلى تقييم فني", "top_scores")):
        p("\n" + title + ":")
        for t in m[key][:6]:
            x = A[t]
            p("  %-6s %-30s %9s  %7s%%  تقييم %d" % (t, x["name_ar"][:30], f(x["price"], 3),
                                                     f(x["chg_pct"], sign=True), x["score"]))
    if m["stale"]:
        p("\nملحوظة: %d سهم آخر بيانات لهم أقدم من %s (مش متداولة أو موقوفة): %s" % (
            len(m["stale"]), m["date"], " ".join(m["stale"][:12])))
    p("\n" + DISCLAIMER)
    return 0


def cmd_scan(a, cfg):
    m = _market(cfg)
    A = m["analyses"]
    hits = m["hits"]
    if not a.all:
        hits = [h for h in hits if h["kind"] in ("bull", "watch")]
    if a.setup:
        hits = [h for h in hits if h["setup"] == a.setup]
    p("مسح %s: %d سهم سائل (قيمة تداول ≥ %s جنيه/يوم) من %d. %d إشارة." % (
        m["date"], len(m["liquid"]), f(cfg["min_value_traded_egp"], 0), len(A), len(hits)))
    cur = None
    for h in hits:
        if h["label"] != cur:
            cur = h["label"]
        hist = h["history"] or {}
        h20, b20 = hist.get("fwd20"), hist.get("base20")
        hx = ""
        if h20 and b20:
            hx = "  | تاريخيًا بعد 20 يوم: صعد %s%% من %d مرة (أي يوم: %s%%)" % (
                h20["win_pct"], h20["n"], b20["win_pct"])
        p("  %-6s %-26s %-24s %9s %7s%%  تقييم %d%s" % (
            h["ticker"], A[h["ticker"]]["name_ar"][:26], h["label"], f(h["price"], 3),
            f(h["chg_pct"], sign=True), h["score"], hx))
    if a.json:
        common.write_json(os.path.join(common.DATA_DIR, "scan.json"), {"date": m["date"], "hits": hits})
    p("\nالمسح بيطلّع أسهم طابقت قاعدة على الشارت، مش قايمة شراء. " + DISCLAIMER)
    return 0 if hits else 1


def _one(t, cfg, paths=4000):
    rec = data.load(t)
    if not rec:
        try:
            rec = data.fetch(t, cfg["history_range"])
            data.save(rec)
        except Exception as e:
            raise SystemExit("مش لاقي بيانات لـ %s: %s" % (t, e))
    a = analysis.analyze(rec, with_sim=False)
    if not a:
        raise SystemExit("بيانات %s قليلة جدًا للتحليل." % t)
    a["outlook"] = analysis.simulate(rec["bars"]["c"], paths=paths)
    a["name_ar"] = universe.name_ar(t, a["name_en"])
    a["sector"] = universe.sector(t)
    rank = None
    try:
        m = market.run(universe.tickers(cfg), cfg)
        rank = ((m or {}).get("analyses", {}).get(t) or {}).get("rs_rank")
    except Exception:
        pass
    a["rs_rank"] = rank
    s = analysis.Series(rec["bars"])
    a["score"], a["score_label"], a["score_parts"] = analysis.score(s, rank)
    return a


def cmd_analyze(a, cfg):
    t = a.ticker.upper().replace(".CA", "")
    x = _one(t, cfg)
    if a.json:
        print(json.dumps(x, ensure_ascii=False, indent=1, default=str))
        return 0
    p("%s — %s (%s) — إغلاق %s" % (t, x["name_ar"], x["sector"], x["date"]))
    p("السعر %s جنيه (%s%%)  مدى اليوم %s – %s  حجم %s (×%s من متوسط 20 يوم)" % (
        f(x["price"], 3), f(x["chg_pct"], sign=True), f(x["low"], 3), f(x["high"], 3),
        f(x["volume"], 0), f(x["volume_ratio"], 1)))
    r = x["ret"]
    p("الأداء: أسبوع %s%%  شهر %s%%  3 شهور %s%%  6 شهور %s%%  سنة %s%%  من أول السنة %s%%" % tuple(
        f(v, sign=True) for v in (r["1w"], r["1m"], r["3m"], r["6m"], r["1y"], x["ytd"])))
    p("52 أسبوع: %s – %s  (السعر %s%% من القمة)" % (f(x["lo52"], 3), f(x["hi52"], 3),
                                                   f(common.pct(x["price"], x["hi52"]), sign=True)))
    p("\nالمؤشرات: متوسط 20=%s  50=%s  200=%s | RSI %s | MACD %s (إشارة %s) | ATR %s (%s%%) | تذبذب سنوي %s%%" % (
        f(x["sma20"], 3), f(x["sma50"], 3), f(x["sma200"], 3), f(x["rsi"], 1), f(x["macd"], 3),
        f(x["macd_signal"], 3), f(x["atr"], 3), f(x["atr_pct"], 2), f(x["vol_annual"], 1)))
    lv = x["levels"]
    p("الدعوم: %s | المقاومات: %s" % (" ، ".join(f(v, 3) for v in lv["support"]) or "-",
                                      " ، ".join(f(v, 3) for v in lv["resistance"]) or "-"))
    p("\nالتقييم الفني: %d/100 — %s" % (x["score"], x["score_label"]))
    names = {"trend": "الاتجاه", "momentum": "الزخم", "relative_strength": "القوة النسبية",
             "position_52w": "الموقع من القمة", "volume": "حجم التداول"}
    p("  " + "  ".join("%s %d/%d" % (names[k], v, mx) for k, (v, mx) in x["score_parts"].items()))
    if x["setups"]:
        p("\nالإشارات اليوم: " + "، ".join(analysis.SETUPS[s][0] for s in x["setups"]))
        for s, h in (x.get("setup_history") or {}).items():
            if h["fwd20"] and h["base20"]:
                p("  %s: حصلت %d مرة في آخر سنتين؛ بعد 20 يوم صعد السهم %s%% من المرات (وسيط %s%%)، مقارنة بـ %s%% في أي يوم عادي." % (
                    analysis.SETUPS[s][0], h["fwd20"]["n"], h["fwd20"]["win_pct"],
                    f(h["fwd20"]["median"], sign=True), h["base20"]["win_pct"]))
    o = x["outlook"]
    if o:
        p("\nالنظرة الاحتمالية (%d مسار، محاكاة من تحركات السهم اليومية في آخر %d يوم، seed %d):" % (
            o["paths"], o["lookback_days"], o["seed"]))
        for h, lab in (("5", "أسبوع"), ("20", "شهر"), ("60", "3 شهور")):
            z = o["horizons"][h]
            p("  بعد %-7s الوسيط %s  | 50%% من المسارات بين %s و %s | 90%% بين %s و %s | فرصة أعلى من النهارده %s%%" % (
                lab, f(z["p50"], 3), f(z["p25"], 3), f(z["p75"], 3), f(z["p5"], 3), f(z["p95"], 3), z["up_pct"]))
        p("  المحاكاة بتعيد تحركات السنة اللي فاتت بشكل عشوائي؛ لو السنة كانت صاعدة بقوة، النتيجة هتميل للصعود. مش توقع.")
    p("\n" + DISCLAIMER)
    return 0


def cmd_plan(a, cfg):
    t = a.ticker.upper().replace(".CA", "")
    x = _one(t, cfg, paths=500)
    cap = a.capital or cfg["capital_egp"]
    pl = analysis.trade_plan(x, cap, a.risk or cfg["risk_per_trade_pct"], cfg["max_position_pct"],
                             cfg["fee_pct"], a.stop, a.stop_price, a.atr_k)
    if "error" in pl:
        raise SystemExit(pl["error"])
    p("خطة شراء %s (%s) — رأس مال %s جنيه، مخاطرة %s%% = %s جنيه" % (
        t, x["name_ar"], f(cap, 0), a.risk or cfg["risk_per_trade_pct"], f(cap * (a.risk or cfg["risk_per_trade_pct"]) / 100, 0)))
    p("  الدخول       %s" % f(pl["entry"], 3))
    p("  وقف الخسارة  %s  (%s، %s%% تحت الدخول)" % (f(pl["stop"], 3), pl["stop_rule"], pl["risk_pct_of_price"]))
    for tg in pl["targets"]:
        p("  هدف %dR       %s" % (tg["r"], f(tg["price"], 3)))
    if pl["first_resistance"]:
        p("  أقرب مقاومة  %s" % f(pl["first_resistance"], 3))
    p("  الكمية       %d سهم (محدودة بـ %s) — التكلفة %s جنيه شامل العمولة %s%%" % (
        pl["shares"], pl["limited_by"], f(pl["cost_egp"]), cfg["fee_pct"]))
    p("  أقصى خسارة عند الوقف ≈ %s جنيه" % f(pl["max_loss_egp"]))
    p("  " + pl["note"])
    if a.alert:
        portfolio.add_alert(t, "below", pl["stop"], "وقف خسارة من الخطة")
        portfolio.add_alert(t, "above", pl["targets"][1]["price"], "هدف 2R من الخطة")
        p("  اتضاف تنبيهين: تحت %s (الوقف) وفوق %s (هدف 2R)." % (f(pl["stop"], 3), f(pl["targets"][1]["price"], 3)))
    p("\nالنظام مش بينفذ أوامر. التنفيذ من تطبيق السمسار بتاعك بقرارك. " + DISCLAIMER)
    return 0


def _print_news(items, limit=10):
    for it in items[:limit]:
        tags = (" [" + "، ".join(it["tags"]) + "]") if it.get("tags") else ""
        new = "• جديد " if it.get("new") else "  "
        p("  %s%s  %s — %s%s" % (new, it["time"][5:16].replace("T", " "), it["title"], it["source"], tags))


def cmd_news(a, cfg):
    ts = [t.upper() for t in a.tickers] if a.tickers else []
    if a.portfolio or not ts:
        ts += [r for r in portfolio.holdings() if portfolio.holdings()[r]["qty"] > 0]
        if not a.tickers:
            ts += cfg.get("watchlist", [])
    ts = list(dict.fromkeys(ts))
    col = news.collect(ts, days=a.days or cfg["news_days"], market=not a.no_market)
    n = news.mark_new(col)
    if col["market"]:
        p("أخبار السوق والاقتصاد (Google News، آخر %d يوم):" % (a.days or cfg["news_days"]))
        _print_news(col["market"], 12)
    for t, items in col["stocks"].items():
        p("\n%s — %s: %s" % (t, universe.name_ar(t), "%d خبر" % len(items) if items else "مافيش أخبار"))
        _print_news(items, 6)
    for e in col["errors"]:
        p("تعذر: " + e)
    common.write_json(os.path.join(common.DATA_DIR, "news.json"), col)
    p("\n%d خبر جديد. العناوين خيوط مش حقائق: افتح الخبر قبل ما تبني عليه قرار." % n)
    return 0


def cmd_portfolio(a, cfg):
    act = a.action or "show"
    if act in ("buy", "sell", "dividend"):
        if not (a.ticker and a.qty and a.price):
            raise SystemExit("مثال: egx.py portfolio %s COMI --qty 100 --price 81.2 [--date 2026-12-03]" % act)
        tx = portfolio.add_tx(act, a.ticker, a.qty, a.price,
                              a.date or common.now_cairo().date().isoformat(), cfg["fee_pct"], a.note or "")
        p("اتسجل: %s %g %s بسعر %s (عمولة %s جنيه). رقم العملية %s" % (
            {"buy": "شراء", "sell": "بيع", "dividend": "توزيع"}[act], tx["qty"], tx["ticker"],
            f(tx["price"], 3), f(tx["fee"]), tx["id"]))
        return 0
    if act in ("deposit", "withdraw"):
        if not a.amount:
            raise SystemExit("مثال: egx.py portfolio deposit --amount 50000")
        portfolio.add_tx(act, "", 1, a.amount, a.date or common.now_cairo().date().isoformat(), 0)
        p("اتسجل %s %s جنيه." % ("إيداع" if act == "deposit" else "سحب", f(a.amount)))
        return 0
    if act == "history":
        for tx in portfolio.load_pf()["transactions"]:
            p("  %s %s %-8s %-6s %10g × %s  عمولة %s  %s" % (tx["id"], tx["date"], tx["type"], tx["ticker"],
                                                          tx["qty"], f(tx["price"], 3), f(tx["fee"]), tx["note"]))
        return 0
    prices = {}
    for t in portfolio.holdings():
        rec = data.load(t)
        if rec:
            prices[t] = rec["bars"]["c"][-1]
    v = portfolio.valuation(prices, {t: universe.sector(t) for t in prices})
    if not v["rows"] and not v["cash"]:
        p("المحفظة فاضية. ابدأ بـ: egx.py portfolio deposit --amount 100000 ثم portfolio buy ...")
        return 0
    p("المحفظة (أسعار آخر إغلاق محفوظ):")
    for r in v["rows"]:
        p("  %-6s %-26s %8g سهم  متوسط %s  السعر %s  القيمة %s  ربح/خسارة %s (%s%%)  وزن %s%%" % (
            r["ticker"], universe.name_ar(r["ticker"])[:26], r["qty"], f(r["avg_cost"], 3), f(r["price"], 3),
            f(r["value"]), f(r["pnl"], sign=True), f(r["pnl_pct"], sign=True), f(r["weight_pct"], 1)))
    p("الكاش %s | قيمة الأسهم %s | الإجمالي %s جنيه" % (f(v["cash"]), f(v["market_value"]), f(v["equity"])))
    p("ربح/خسارة غير محققة %s (%s%%) | محققة %s | توزيعات %s" % (
        f(v["unrealized"], sign=True), f(v["unrealized_pct"], sign=True), f(v["realized"], sign=True), f(v["dividends"])))
    if v["by_sector"]:
        p("التوزيع القطاعي: " + " | ".join("%s %s%%" % (k, f(val / v["equity"] * 100, 1))
                                          for k, val in v["by_sector"].items() if v["equity"]))
    return 0


def cmd_alerts(a, cfg):
    act = a.action or "list"
    if act == "add":
        if not (a.ticker and a.type):
            raise SystemExit("مثال: egx.py alerts add COMI --type above --value 85\nالأنواع: " +
                             "، ".join("%s (%s)" % kv for kv in portfolio.ALERT_TYPES.items()))
        r = portfolio.add_alert(a.ticker, a.type, a.value, a.note or "")
        p("اتضاف تنبيه %s: %s %s %s" % (r["id"], r["ticker"], portfolio.ALERT_TYPES[r["type"]], r["value"] or ""))
        return 0
    if act == "remove":
        p("اتشال." if portfolio.remove_alert(a.ticker or "") else "مش لاقي التنبيه ده.")
        return 0
    if act == "rearm":
        al = portfolio.load_alerts()
        for r in al["rules"]:
            if a.ticker in (None, r["id"], r["ticker"]):
                r["active"], r["last_fired"] = True, None
        common.write_json(portfolio.AL(), al)
        p("اتفعّلت تاني.")
        return 0
    if act == "check":
        m = _market(cfg)
        fired = portfolio.check_alerts(m["analyses"], m["date"])
        for r in fired:
            p("🔔 %s %s: %s — %s %s" % (r["ticker"], universe.name_ar(r["ticker"]),
                                       portfolio.ALERT_TYPES[r["type"]], r["message"], r["note"]))
        if not fired:
            p("مافيش تنبيهات اتحققت على إغلاق %s." % m["date"])
        return 0 if fired else 1
    rules = portfolio.load_alerts()["rules"]
    if not rules:
        p("مافيش تنبيهات. مثال: egx.py alerts add COMI --type above --value 85")
    for r in rules:
        p("  %s %-6s %-26s %-6s %s %s %s" % (r["id"], r["ticker"], portfolio.ALERT_TYPES[r["type"]], r["value"] or "",
                                           "مفعّل" if r.get("active", True) else "متوقف", r.get("last_fired") or "", r["note"]))
    return 0


def build_brief(cfg, with_news=True):
    """Markdown daily brief: market, portfolio, alerts, signals, news."""
    m = _market(cfg)
    A = m["analyses"]
    L = []
    ix, b = m["index"], m["breadth"]
    L.append("# ملخص البورصة المصرية — %s" % m["date"])
    if m["egx30"]:
        L.append("**EGX30** %s نقطة (%s%%)." % (f(m["egx30"]["price"]), f(m["egx30"]["chg_pct"], sign=True)))
    if ix:
        L.append("أكبر 30 سهم سيولة (مؤشر محسوب بأوزان متساوية): أسبوع %s%%، من أول السنة %s%%، %s متوسط 200 يوم." % (
            f(ix["ret"]["1w"], sign=True), f(ix["ytd"], sign=True), "فوق" if ix["above_sma200"] else "تحت"))
    L.append("الاتساع: %d صاعد / %d هابط. %s%% من الأسهم فوق متوسط 50 يوم. قيمة التداول %s جنيه." % (
        b["advancing"], b["declining"], b["above_sma50_pct"], f(b["total_value_egp"], 0)))
    if m["sectors"]:
        L.append("أقوى قطاع اليوم: %s (%s%%)، وأضعف قطاع: %s (%s%%)." % (
            m["sectors"][0]["sector"], f(m["sectors"][0]["chg_median"], sign=True),
            m["sectors"][-1]["sector"], f(m["sectors"][-1]["chg_median"], sign=True)))
    fired = portfolio.check_alerts(A, m["date"])
    if fired:
        L.append("\n## 🔔 تنبيهات")
        for r in fired:
            L.append("- **%s** %s: %s — %s %s" % (r["ticker"], universe.name_ar(r["ticker"]),
                                                  portfolio.ALERT_TYPES[r["type"]], r["message"], r["note"]))
    hold = {t: h for t, h in portfolio.holdings().items() if h["qty"] > 0}
    if hold:
        v = portfolio.valuation({t: A[t]["price"] for t in hold if t in A},
                                {t: universe.sector(t) for t in hold})
        L.append("\n## المحفظة")
        L.append("الإجمالي %s جنيه، ربح/خسارة غير محققة %s (%s%%)." % (
            f(v["equity"]), f(v["unrealized"], sign=True), f(v["unrealized_pct"], sign=True)))
        for r in v["rows"]:
            x = A.get(r["ticker"], {})
            warn = [analysis.SETUPS[s][0] for s in x.get("setups", []) if analysis.SETUPS[s][1] in ("bear", "warn")]
            L.append("- %s: %s (%s%% اليوم)، ربح/خسارة %s%%%s" % (
                r["ticker"], f(r["price"], 3), f(x.get("chg_pct"), sign=True), f(r["pnl_pct"], sign=True),
                ("، ⚠️ " + "، ".join(warn)) if warn else ""))
    bulls = [h for h in m["hits"] if h["kind"] == "bull"][:10]
    if bulls:
        L.append("\n## إشارات فنية إيجابية (أسهم سائلة)")
        for h in bulls:
            hist = (h["history"] or {}).get("fwd20")
            L.append("- **%s** %s — %s، %s (%s%%)، تقييم %d%s" % (
                h["ticker"], A[h["ticker"]]["name_ar"], h["label"], f(h["price"], 3), f(h["chg_pct"], sign=True),
                h["score"], ("، تاريخيًا صعد بعد 20 يوم في %s%% من %d مرة" % (hist["win_pct"], hist["n"])) if hist else ""))
    wl = [t for t in cfg.get("watchlist", []) if t in A]
    if wl:
        L.append("\n## قائمة المتابعة")
        for t in wl:
            x = A[t]
            L.append("- %s %s: %s (%s%%)، RSI %s، تقييم %d (%s)" % (
                t, x["name_ar"], f(x["price"], 3), f(x["chg_pct"], sign=True), f(x["rsi"], 0), x["score"], x["score_label"]))
    if with_news:
        try:
            col = news.collect(list(hold) + wl, days=1, market=True, per_ticker=3)
            news.mark_new(col)
            common.write_json(os.path.join(common.DATA_DIR, "news.json"), col)
            fresh = [it for it in col["market"] if it.get("new")][:6]
            if fresh:
                L.append("\n## أخبار جديدة عن السوق")
                L += ["- %s — %s" % (it["title"], it["source"]) for it in fresh]
            for t, items in col["stocks"].items():
                items = [it for it in items if it.get("new")]
                if items:
                    L.append("\n**أخبار %s**" % t)
                    L += ["- %s — %s" % (it["title"], it["source"]) for it in items]
        except Exception as e:
            L.append("\n(تعذر جلب الأخبار: %s)" % str(e)[:80])
    L.append("\n---\n_%s البيانات من Yahoo Finance (يومي، مجاني وغير رسمي) والأخبار من Google News._" % DISCLAIMER)
    return "\n".join(L), m, fired


def cmd_brief(a, cfg):
    text, m, fired = build_brief(cfg, with_news=not a.no_news)
    path = os.path.join(common.DATA_DIR, "brief.md")
    common.ensure_dir(common.DATA_DIR)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(text)
    return 0


def cmd_dashboard(a, cfg):
    from egxlib import dashboard
    m = _market(cfg, sim=True)
    out = dashboard.build(m, cfg, a.out)
    p("الداشبورد اتبنى: %s (%d سهم، بيانات %s). افتحه في المتصفح." % (out, len(m["analyses"]), m["date"]))
    return 0


def cmd_sync(a, cfg):
    """Pull, then commit and push the private data repo (if USER_DIR is one)."""
    import subprocess
    d = common.USER_DIR
    if not os.path.isdir(os.path.join(d, ".git")):
        p("ملفاتك محلية في %s ومش في مستودع git، فمافيش مزامنة." % d)
        return 1
    g = lambda *args: subprocess.run(["git", "-C", d, *args], capture_output=True, text=True)
    has_remote_main = g("ls-remote", "--heads", "origin", "main").stdout.strip()
    if has_remote_main and a.direction in ("pull", "both"):
        r = g("pull", "--rebase", "--autostash", "origin", "main")
        p("سحب: " + ("تم" if r.returncode == 0 else r.stderr.strip()[-200:]))
    if a.direction in ("push", "both"):
        g("add", "-A")
        if g("diff", "--cached", "--quiet").returncode == 0:
            p("مافيش تغييرات تتحفظ.")
            return 0
        msg = a.message or "تحديث بيانات EGX " + common.now_cairo().strftime("%Y-%m-%d %H:%M")
        r = g("commit", "-q", "-m", msg)
        if r.returncode:
            raise SystemExit(r.stderr.strip())
        r = g("push", "-u", "origin", "HEAD:main")
        p("حفظ في المستودع الخاص: " + ("تم" if r.returncode == 0 else r.stderr.strip()[-200:]))
        return r.returncode
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="egx.py", description="نظام البورصة المصرية")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("update"); s.add_argument("tickers", nargs="*")
    s = sub.add_parser("session"); s.add_argument("--now")
    sub.add_parser("market")
    s = sub.add_parser("scan"); s.add_argument("--all", action="store_true"); s.add_argument("--setup"); s.add_argument("--json", action="store_true")
    s = sub.add_parser("analyze"); s.add_argument("ticker"); s.add_argument("--json", action="store_true")
    s = sub.add_parser("plan"); s.add_argument("ticker"); s.add_argument("--capital", type=float)
    s.add_argument("--risk", type=float); s.add_argument("--stop", default="atr", choices=["atr", "ma50", "support", "price"])
    s.add_argument("--stop-price", type=float); s.add_argument("--atr-k", type=float, default=2.0)
    s.add_argument("--alert", action="store_true")
    s = sub.add_parser("news"); s.add_argument("tickers", nargs="*"); s.add_argument("--days", type=int)
    s.add_argument("--portfolio", action="store_true"); s.add_argument("--no-market", action="store_true")
    s = sub.add_parser("portfolio"); s.add_argument("action", nargs="?", choices=["show", "buy", "sell", "dividend", "deposit", "withdraw", "history"])
    s.add_argument("ticker", nargs="?"); s.add_argument("--qty", type=float); s.add_argument("--price", type=float)
    s.add_argument("--amount", type=float); s.add_argument("--date"); s.add_argument("--note")
    s = sub.add_parser("alerts"); s.add_argument("action", nargs="?", choices=["list", "add", "remove", "check", "rearm"])
    s.add_argument("ticker", nargs="?"); s.add_argument("--type"); s.add_argument("--value"); s.add_argument("--note")
    s = sub.add_parser("brief"); s.add_argument("--no-news", action="store_true")
    s = sub.add_parser("dashboard"); s.add_argument("--out")
    s = sub.add_parser("sync"); s.add_argument("direction", nargs="?", default="both", choices=["pull", "push", "both"])
    s.add_argument("--message")
    a = ap.parse_args(argv)
    cfg = common.load_config()
    try:
        return globals()["cmd_" + a.cmd](a, cfg)
    except ValueError as e:
        raise SystemExit(str(e))


if __name__ == "__main__":
    sys.exit(main())
