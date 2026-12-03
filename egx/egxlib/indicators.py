"""Technical indicators on plain lists. Each returns a list the same length
as its input, with None where there is not enough history yet."""
import math


def sma(xs, n):
    out, s = [None] * len(xs), 0.0
    for i, x in enumerate(xs):
        s += x
        if i >= n:
            s -= xs[i - n]
        if i >= n - 1:
            out[i] = s / n
    return out


def ema(xs, n):
    out = [None] * len(xs)
    if len(xs) < n:
        return out
    k = 2.0 / (n + 1)
    e = sum(xs[:n]) / n
    out[n - 1] = e
    for i in range(n, len(xs)):
        e = xs[i] * k + e * (1 - k)
        out[i] = e
    return out


def rsi(closes, n=14):
    """Wilder's RSI."""
    out = [None] * len(closes)
    if len(closes) <= n:
        return out
    gains = losses = 0.0
    for i in range(1, n + 1):
        d = closes[i] - closes[i - 1]
        gains += max(d, 0)
        losses += max(-d, 0)
    ag, al = gains / n, losses / n
    out[n] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    for i in range(n + 1, len(closes)):
        d = closes[i] - closes[i - 1]
        ag = (ag * (n - 1) + max(d, 0)) / n
        al = (al * (n - 1) + max(-d, 0)) / n
        out[i] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def macd(closes, fast=12, slow=26, sig=9):
    ef, es = ema(closes, fast), ema(closes, slow)
    line = [a - b if a is not None and b is not None else None for a, b in zip(ef, es)]
    vals = [x for x in line if x is not None]
    sl = ema(vals, sig)
    signal = [None] * (len(line) - len(vals)) + sl
    hist = [a - b if a is not None and b is not None else None for a, b in zip(line, signal)]
    return line, signal, hist


def atr(highs, lows, closes, n=14):
    tr = [None] * len(closes)
    for i in range(len(closes)):
        if i == 0:
            tr[i] = highs[i] - lows[i]
        else:
            pc = closes[i - 1]
            tr[i] = max(highs[i] - lows[i], abs(highs[i] - pc), abs(lows[i] - pc))
    out = [None] * len(closes)
    if len(tr) < n:
        return out
    a = sum(tr[:n]) / n
    out[n - 1] = a
    for i in range(n, len(tr)):
        a = (a * (n - 1) + tr[i]) / n
        out[i] = a
    return out


def bollinger(closes, n=20, k=2.0):
    mid = sma(closes, n)
    up, lo = [None] * len(closes), [None] * len(closes)
    for i in range(n - 1, len(closes)):
        w = closes[i - n + 1:i + 1]
        m = mid[i]
        sd = math.sqrt(sum((x - m) ** 2 for x in w) / n)
        up[i], lo[i] = m + k * sd, m - k * sd
    return up, mid, lo


def log_returns(closes):
    return [math.log(closes[i] / closes[i - 1]) for i in range(1, len(closes))
            if closes[i] > 0 and closes[i - 1] > 0]


def volatility_annual(closes, n=60):
    r = log_returns(closes[-(n + 1):])
    if len(r) < 10:
        return None
    m = sum(r) / len(r)
    sd = math.sqrt(sum((x - m) ** 2 for x in r) / (len(r) - 1))
    return sd * math.sqrt(250) * 100


def pivots(highs, lows, window=5, lookback=120):
    """Swing highs/lows over the lookback: candidate resistance and support."""
    n = len(highs)
    start = max(window, n - lookback)
    res, sup = [], []
    for i in range(start, n - window):
        h, lo = highs[i], lows[i]
        if h == max(highs[i - window:i + window + 1]):
            res.append(h)
        if lo == min(lows[i - window:i + window + 1]):
            sup.append(lo)
    return sup, res


def cluster_levels(levels, tol_pct=1.5):
    """Merge levels within tol_pct of each other; returns [(level, touches)]."""
    out = []
    for x in sorted(levels):
        if out and abs(x / out[-1][0] - 1) * 100 <= tol_pct:
            lvl, n = out[-1]
            out[-1] = ((lvl * n + x) / (n + 1), n + 1)
        else:
            out.append((x, 1))
    return out


def last(xs):
    for x in reversed(xs):
        if x is not None:
            return x
    return None
