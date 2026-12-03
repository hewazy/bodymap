"""Per-stock analysis: indicators, setups, levels, a technical score, and a
probabilistic outlook (block-bootstrap simulation + the stock's own history
after the same setup).

Nothing here predicts the future. The outlook says what the stock's own
last year of daily moves produces when replayed at random, and what
happened after past occurrences of the same setup. Both are reality checks,
not promises; news, results and the market can do what history never did.
"""
import math
import random

from . import indicators as ind

SETUPS = {
    "breakout_20d": ("اختراق قمة 20 يوم", "bull"),
    "high_52w": ("قمة 52 أسبوع جديدة", "bull"),
    "bull_flag": ("علم صاعد", "bull"),
    "reclaim_ma50": ("استعادة متوسط 50 يوم", "bull"),
    "golden_cross": ("تقاطع ذهبي (50 فوق 200)", "bull"),
    "macd_cross_up": ("تقاطع MACD صاعد", "bull"),
    "volume_surge_up": ("صعود بحجم تداول استثنائي", "bull"),
    "oversold": ("تشبع بيعي (RSI تحت 30)", "watch"),
    "oversold_bounce": ("ارتداد من تشبع بيعي", "bull"),
    "overbought": ("تشبع شرائي (RSI فوق 75)", "warn"),
    "breakdown_20d": ("كسر قاع 20 يوم", "bear"),
    "death_cross": ("تقاطع الموت (50 تحت 200)", "bear"),
    "lose_ma50": ("كسر متوسط 50 يوم", "bear"),
}


class Series:
    """Arrays and indicators for one stock, computed once."""

    def __init__(self, bars):
        self.d = bars["d"]
        self.o, self.h, self.l, self.c, self.v = (bars[k] for k in "ohlcv")
        c = self.c
        self.n = len(c)
        self.sma20 = ind.sma(c, 20)
        self.sma50 = ind.sma(c, 50)
        self.sma200 = ind.sma(c, 200)
        self.rsi = ind.rsi(c, 14)
        self.macd, self.macd_sig, self.macd_hist = ind.macd(c)
        self.atr = ind.atr(self.h, self.l, c, 14)
        self.vavg20 = ind.sma([float(x) for x in self.v], 20)
        self.bb_up, _, self.bb_lo = ind.bollinger(c, 20, 2.0)


def setups_at(s, i):
    """Setup keys that fire on bar i (uses only bars up to i)."""
    out = []
    if i < 21:
        return out
    c, h, lo = s.c, s.h, s.l
    prev_hi20 = max(h[i - 20:i])
    prev_lo20 = min(lo[i - 20:i])
    if c[i] > prev_hi20:
        out.append("breakout_20d")
    if i >= 250 and c[i] >= max(h[i - 249:i]):
        out.append("high_52w")
    if c[i] < prev_lo20:
        out.append("breakdown_20d")
    if i >= 15:
        base = c[i - 15]
        run = c[i - 5] / base - 1 if base else 0
        w = c[i - 4:i + 1]
        if run > 0.10 and (max(w) / min(w) - 1) < 0.05 and c[i] >= c[i - 5] * 0.97:
            out.append("bull_flag")
    m50, m50p = s.sma50[i], s.sma50[i - 1]
    if m50 and m50p:
        if c[i - 1] < m50p and c[i] > m50:
            out.append("reclaim_ma50")
        if c[i - 1] > m50p and c[i] < m50:
            out.append("lose_ma50")
    a, b, ap, bp = s.sma50[i], s.sma200[i], s.sma50[i - 1], s.sma200[i - 1]
    if a and b and ap and bp:
        if ap <= bp and a > b:
            out.append("golden_cross")
        if ap >= bp and a < b:
            out.append("death_cross")
    mh, mhp = s.macd_hist[i], s.macd_hist[i - 1]
    if mh is not None and mhp is not None and mhp <= 0 < mh:
        out.append("macd_cross_up")
    va = s.vavg20[i - 1]
    if va and s.v[i] > 2.5 * va and c[i] > c[i - 1] * 1.01:
        out.append("volume_surge_up")
    r, rp = s.rsi[i], s.rsi[i - 1]
    if r is not None:
        if r < 30:
            out.append("oversold")
        if r > 75:
            out.append("overbought")
        if rp is not None and rp < 30 and c[i] > c[i - 1]:
            out.append("oversold_bounce")
    return out


def _fwd(c, i, k):
    return (c[i + k] / c[i] - 1) * 100 if i + k < len(c) and c[i] else None


def _stats(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    n = len(xs)
    med = xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2
    return {"n": n, "win_pct": round(100.0 * sum(x > 0 for x in xs) / n, 1),
            "median": round(med, 2), "avg": round(sum(xs) / n, 2),
            "worst": round(xs[0], 2), "best": round(xs[-1], 2)}


def setup_history(s, key, gap=5):
    """Forward 5/20-day returns after every past firing of a setup in this
    stock (firings closer than `gap` bars to the previous one are skipped),
    plus the same stats for every day as the base rate."""
    f5, f20, last_i = [], [], -999
    for i in range(21, s.n - 1):
        if i - last_i < gap:
            continue
        if key in setups_at(s, i):
            last_i = i
            f5.append(_fwd(s.c, i, 5))
            f20.append(_fwd(s.c, i, 20))
    base5 = [_fwd(s.c, i, 5) for i in range(21, s.n)]
    base20 = [_fwd(s.c, i, 20) for i in range(21, s.n)]
    return {"fwd5": _stats(f5), "fwd20": _stats(f20),
            "base5": _stats(base5), "base20": _stats(base20)}


def simulate(closes, horizons=(5, 20, 60), paths=4000, block=5, lookback=250, seed=7,
             band_days=20):
    """Block-bootstrap the last `lookback` daily log returns. Returns the
    distribution of the price after each horizon and daily percentile bands
    for the first `band_days` days (a fan chart)."""
    r = ind.log_returns(closes[-(lookback + 1):])
    if len(r) < 60:
        return None
    rng = random.Random(seed)
    p0 = closes[-1]
    H = max(max(horizons), band_days)
    ends = {h: [] for h in horizons}
    bands = [[] for _ in range(band_days)]
    nb = len(r) - block + 1
    for _ in range(paths):
        acc, day = 0.0, 0
        while day < H:
            st = rng.randrange(nb)
            for k in range(block):
                if day >= H:
                    break
                acc += r[st + k]
                day += 1
                if day <= band_days:
                    bands[day - 1].append(p0 * math.exp(acc))
                if day in ends:
                    ends[day].append(p0 * math.exp(acc))

    def pcts(xs):
        xs.sort()
        q = lambda p: xs[min(len(xs) - 1, int(p * len(xs)))]
        return {"p5": q(0.05), "p25": q(0.25), "p50": q(0.50), "p75": q(0.75), "p95": q(0.95)}

    out = {"paths": paths, "seed": seed, "lookback_days": len(r), "block": block, "horizons": {}}
    for h, xs in ends.items():
        n = len(xs)
        p = pcts(xs)
        out["horizons"][str(h)] = {
            **{k: round(v, 4) for k, v in p.items()},
            "up_pct": round(100.0 * sum(x > p0 for x in xs) / n, 1),
            "up10_pct": round(100.0 * sum(x > p0 * 1.10 for x in xs) / n, 1),
            "down10_pct": round(100.0 * sum(x < p0 * 0.90 for x in xs) / n, 1),
        }
    out["bands"] = [{k: round(v, 4) for k, v in pcts(b).items()} for b in bands]
    return out


def score(s, rs_rank=None):
    """0-100 technical score from trend, momentum and position. Returns
    (score, label, parts). rs_rank is the stock's 3-month return percentile
    across the market (0-100), filled in by the market pass."""
    i = s.n - 1
    c = s.c[i]
    parts = {}
    m50, m200 = s.sma50[i], s.sma200[i]
    t = 0
    if m50:
        t += 10 if c > m50 else 0
    if m200:
        t += 10 if c > m200 else 0
        if m50:
            t += 10 if m50 > m200 else 0
    elif m50:
        t += 5
    parts["trend"] = (t, 30)
    r = s.rsi[i]
    if r is None:
        m = 10
    elif 50 <= r <= 70:
        m = 20
    elif 70 < r <= 80:
        m = 14
    elif r > 80:
        m = 8
    elif 40 <= r < 50:
        m = 10
    else:
        m = 4
    if s.macd_hist[i] is not None and s.macd_hist[i] > 0:
        m += 5
    parts["momentum"] = (m, 25)
    rsv = 10 if rs_rank is None else round(rs_rank / 100 * 20)
    parts["relative_strength"] = (rsv, 20)
    hi = max(s.h[-250:])
    dd = (c / hi - 1) * 100 if hi else 0
    pos = 15 if dd > -10 else 10 if dd > -20 else 5 if dd > -35 else 0
    parts["position_52w"] = (pos, 15)
    va20 = ind.last(s.vavg20)
    va60 = sum(s.v[-60:]) / max(1, len(s.v[-60:]))
    vol = 10 if va20 and va20 > va60 * 1.1 and c > (s.sma20[i] or c) else 5 if va20 and va20 > va60 * 0.8 else 2
    parts["volume"] = (vol, 10)
    total = sum(p for p, _ in parts.values())
    label = ("إيجابي قوي" if total >= 75 else "إيجابي" if total >= 60 else
             "محايد" if total >= 45 else "سلبي" if total >= 30 else "سلبي قوي")
    return total, label, parts


def levels(s, price):
    sup, res = ind.pivots(s.h, s.l, 5, 180)
    sup = [lv for lv, _ in ind.cluster_levels(sup) if lv < price]
    res = [lv for lv, _ in ind.cluster_levels(res) if lv > price]
    return {"support": [round(x, 3) for x in sorted(sup, reverse=True)[:3]],
            "resistance": [round(x, 3) for x in sorted(res)[:3]]}


def ret(c, k):
    return (c[-1] / c[-1 - k] - 1) * 100 if len(c) > k and c[-1 - k] else None


def analyze(rec, with_sim=True, with_history=True):
    s = Series(rec["bars"])
    if s.n < 30:
        return None
    i = s.n - 1
    c = s.c
    price = c[i]
    act = setups_at(s, i)
    out = {
        "ticker": rec["ticker"], "name_en": rec.get("name_en", ""), "date": s.d[i],
        "price": price, "prev": c[i - 1], "chg_pct": round(ret(c, 1) or 0, 2),
        "open": s.o[i], "high": s.h[i], "low": s.l[i], "volume": s.v[i],
        "value_egp": round(price * s.v[i]),
        "avg_value_20d": round(sum(a * b for a, b in zip(c[-20:], s.v[-20:])) / min(20, s.n)),
        "ret": {k: (round(ret(c, n), 2) if ret(c, n) is not None else None)
                for k, n in (("1w", 5), ("1m", 21), ("3m", 63), ("6m", 126), ("1y", 250))},
        "ytd": None,
        "hi52": max(s.h[-250:]), "lo52": min(s.l[-250:]),
        "sma20": s.sma20[i], "sma50": s.sma50[i], "sma200": s.sma200[i],
        "rsi": s.rsi[i], "macd": s.macd[i], "macd_signal": s.macd_sig[i], "macd_hist": s.macd_hist[i],
        "atr": s.atr[i], "atr_pct": (s.atr[i] / price * 100) if s.atr[i] else None,
        "vol_annual": ind.volatility_annual(c),
        "volume_ratio": (s.v[i] / s.vavg20[i - 1]) if s.vavg20[i - 1] else None,
        "setups": act,
        "levels": levels(s, price),
    }
    year = s.d[i][:4]
    first = next((k for k, d in enumerate(s.d) if d[:4] == year), None)
    if first and first > 0 and c[first - 1]:
        out["ytd"] = round((price / c[first - 1] - 1) * 100, 2)
    if with_history:
        out["setup_history"] = {k: setup_history(s, k) for k in act if SETUPS[k][1] in ("bull", "bear", "watch")}
    if with_sim:
        out["outlook"] = simulate(c)
    return out


def trade_plan(a, capital, risk_pct, max_pos_pct, fee_pct, stop_rule="atr", stop_price=None, atr_k=2.0):
    """Long plan in EGP: stop, 1R/2R/3R targets and the share count that
    keeps the loss at the stop within risk_pct of capital."""
    price = a["price"]
    if stop_rule == "price" and stop_price:
        stop, why = float(stop_price), "سعرك"
    elif stop_rule == "ma50" and a.get("sma50") and a["sma50"] < price:
        stop, why = a["sma50"] * 0.99, "تحت متوسط 50 يوم بـ 1%"
    elif stop_rule == "support" and a["levels"]["support"]:
        stop, why = a["levels"]["support"][0] * 0.99, "تحت أقرب دعم بـ 1%"
    else:
        if not a.get("atr"):
            return {"error": "مافيش بيانات كفاية لحساب ATR"}
        stop, why = price - atr_k * a["atr"], "%.1f × ATR تحت السعر" % atr_k
    stop = math.floor(stop * 1000) / 1000
    if stop >= price:
        return {"error": "الوقف لازم يكون تحت سعر الدخول"}
    risk_ps = price - stop
    budget_risk = capital * risk_pct / 100
    by_risk = int(budget_risk / (risk_ps + price * fee_pct / 100 * 2))
    by_cap = int(capital * max_pos_pct / 100 / (price * (1 + fee_pct / 100)))
    shares = max(0, min(by_risk, by_cap))
    cost = shares * price * (1 + fee_pct / 100)
    targets = [{"r": r, "price": round(price + r * risk_ps, 3)} for r in (1, 2, 3)]
    res = a["levels"]["resistance"]
    return {
        "entry": price, "stop": stop, "stop_rule": why, "risk_per_share": round(risk_ps, 4),
        "risk_pct_of_price": round(risk_ps / price * 100, 2), "shares": shares,
        "limited_by": "المخاطرة" if by_risk <= by_cap else "أقصى حجم للمركز",
        "cost_egp": round(cost, 2), "max_loss_egp": round(shares * risk_ps + cost * fee_pct / 100, 2),
        "targets": targets, "first_resistance": res[0] if res else None,
        "note": "الوقف خطة مش ضمان: في جلسة سريعة أو فجوة ممكن ينفذ أسوأ من سعره.",
    }
