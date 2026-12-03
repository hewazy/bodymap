"""The market pass: analyse every cached stock, rank relative strength,
measure breadth and sectors, and list what the scanner found."""
from . import analysis, data, universe


def composite(recs, analyses, size=30, base=1000.0):
    """Equal-weight index of the `size` most traded stocks (by 20-day average
    value), chained from daily returns, so any stock missing a day simply
    sits that day out. Yahoo has no EGX30 history, so this stands in for the
    market's trend. It is NOT the official EGX30."""
    ranked = sorted(analyses.values(), key=lambda a: -a["avg_value_20d"])
    members = [a["ticker"] for a in ranked if not a.get("stale", False)][:size]
    if len(members) < 5:
        return None
    series = {}
    for t in members:
        b = recs[t]["bars"]
        series[t] = dict(zip(b["d"], zip(b["o"], b["h"], b["l"], b["c"], b["v"])))
    days = sorted(set().union(*[set(s) for s in series.values()]))
    out = {"d": [], "o": [], "h": [], "l": [], "c": [], "v": []}
    level, prev = base, {}
    for d in days:
        rets_c, rets_h, rets_l, rets_o, vol = [], [], [], [], 0
        for t, s in series.items():
            if d in s:
                o, h, lo, c, v = s[d]
                if t in prev and prev[t]:
                    pc = prev[t]
                    rets_o.append(o / pc - 1)
                    rets_h.append(h / pc - 1)
                    rets_l.append(lo / pc - 1)
                    rets_c.append(c / pc - 1)
                    vol += c * v
                prev[t] = c
        if len(rets_c) < 5:
            continue
        m = lambda xs: sum(xs) / len(xs)
        out["d"].append(d)
        out["o"].append(round(level * (1 + m(rets_o)), 3))
        out["h"].append(round(level * (1 + max(m(rets_h), m(rets_c), m(rets_o))), 3))
        out["l"].append(round(level * (1 + min(m(rets_l), m(rets_c), m(rets_o))), 3))
        level *= 1 + m(rets_c)
        out["c"].append(round(level, 3))
        out["v"].append(int(vol))
    return {"bars": out, "members": members}


def run(tickers, cfg, with_sim=False, sim_paths=1500):
    recs = data.load_all(tickers)
    idx = data.load(universe.INDEX)
    analyses = {}
    for t, rec in recs.items():
        a = analysis.analyze(rec, with_sim=False, with_history=True)
        if not a:
            continue
        if with_sim:
            a["outlook"] = analysis.simulate(rec["bars"]["c"], paths=sim_paths)
        a["name_ar"] = universe.name_ar(t, a["name_en"])
        a["sector"] = universe.sector(t)
        analyses[t] = a
    if not analyses:
        return None
    latest = max(a["date"] for a in analyses.values())
    # relative strength: 3-month return percentile among stocks with data
    r3 = sorted((a["ret"]["3m"], t) for t, a in analyses.items() if a["ret"]["3m"] is not None)
    for k, (_, t) in enumerate(r3):
        analyses[t]["rs_rank"] = round(100.0 * k / max(1, len(r3) - 1))
    for t, a in analyses.items():
        s = analysis.Series(recs[t]["bars"])
        sc, label, parts = analysis.score(s, a.get("rs_rank"))
        a["score"], a["score_label"], a["score_parts"] = sc, label, parts
        a["stale"] = a["date"] != latest
    live = [a for a in analyses.values() if not a["stale"]]
    liquid = [a for a in live if a["avg_value_20d"] >= cfg.get("min_value_traded_egp", 1e6)]
    adv = sum(1 for a in live if a["chg_pct"] > 0)
    dec = sum(1 for a in live if a["chg_pct"] < 0)
    above50 = [a for a in live if a["sma50"]]
    above200 = [a for a in live if a["sma200"]]
    sectors = {}
    for a in live:
        sec = sectors.setdefault(a["sector"], {"n": 0, "chg": [], "m1": [], "value": 0})
        sec["n"] += 1
        sec["chg"].append(a["chg_pct"])
        if a["ret"]["1m"] is not None:
            sec["m1"].append(a["ret"]["1m"])
        sec["value"] += a["value_egp"]
    sec_out = []
    for name, v in sectors.items():
        med = lambda xs: sorted(xs)[len(xs) // 2] if xs else None
        sec_out.append({"sector": name, "stocks": v["n"], "chg_median": med(v["chg"]),
                        "m1_median": med(v["m1"]), "value_egp": v["value"]})
    sec_out.sort(key=lambda x: -(x["chg_median"] if x["chg_median"] is not None else -99))
    index = None
    comp = composite(recs, analyses)
    if comp:
        ia = analysis.analyze({"ticker": "EGX-EW30", "bars": comp["bars"]}, with_sim=False, with_history=False)
        if ia:
            index = {k: ia[k] for k in ("date", "price", "prev", "chg_pct", "ret", "sma50", "sma200",
                                         "rsi", "hi52", "lo52", "ytd")}
            index["above_sma50"] = ia["sma50"] is not None and ia["price"] > ia["sma50"]
            index["above_sma200"] = ia["sma200"] is not None and ia["price"] > ia["sma200"]
            index["members"] = comp["members"]
            index["bars"] = comp["bars"]
    official = None
    # Yahoo's live "price" field is stale for EGX stocks; for the index it has
    # looked right, but only trust it when it agrees with its own previous close.
    if idx and idx.get("price") and idx.get("prev_close") and \
            abs(idx["price"] / idx["prev_close"] - 1) < 0.10:
        official = {"price": idx["price"], "prev_close": idx.get("prev_close"),
                    "chg_pct": idx.get("chg_pct"), "time": idx.get("price_time")}
    hits = []
    for a in liquid:
        for s in a["setups"]:
            hits.append({"ticker": a["ticker"], "setup": s, "label": analysis.SETUPS[s][0],
                         "kind": analysis.SETUPS[s][1], "price": a["price"], "chg_pct": a["chg_pct"],
                         "score": a["score"], "value_egp": a["value_egp"],
                         "history": (a.get("setup_history") or {}).get(s)})
    hits.sort(key=lambda h: (h["kind"] != "bull", -h["score"], -h["value_egp"]))
    by = lambda key, rev=True, src=None: sorted(src or live, key=lambda a: a[key] or 0, reverse=rev)
    return {
        "date": latest,
        "index": index,
        "egx30": official,
        "breadth": {"stocks": len(live), "advancing": adv, "declining": dec,
                    "unchanged": len(live) - adv - dec,
                    "above_sma50_pct": round(100.0 * sum(a["price"] > a["sma50"] for a in above50) / max(1, len(above50)), 1),
                    "above_sma200_pct": round(100.0 * sum(a["price"] > a["sma200"] for a in above200) / max(1, len(above200)), 1),
                    "total_value_egp": sum(a["value_egp"] for a in live)},
        "sectors": sec_out,
        "gainers": [a["ticker"] for a in by("chg_pct", src=liquid)[:8]],
        "losers": [a["ticker"] for a in by("chg_pct", rev=False, src=liquid)[:8]],
        "most_active": [a["ticker"] for a in by("value_egp")[:8]],
        "top_scores": [a["ticker"] for a in by("score", src=liquid)[:10]],
        "hits": hits,
        "analyses": analyses,
        "liquid": [a["ticker"] for a in liquid],
        "stale": sorted(t for t, a in analyses.items() if a["stale"]),
    }
