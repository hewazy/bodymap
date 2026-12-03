"""Portfolio ledger and price alerts, stored in egx/user/ (git-ignored).

The ledger is a list of transactions; holdings, average cost and realised
and unrealised profit are always recomputed from it, so an edit to a past
trade fixes everything after it. Amounts are in EGP and include the fee.
"""
import os
import uuid

from . import common

PF = lambda: os.path.join(common.USER_DIR, "portfolio.json")
AL = lambda: os.path.join(common.USER_DIR, "alerts.json")


def load_pf():
    return common.read_json(PF(), {"cash": 0.0, "transactions": []})


def save_pf(pf):
    common.write_json(PF(), pf)


def add_tx(kind, ticker, qty, price, date, fee_pct, note=""):
    pf = load_pf()
    qty, price = float(qty), float(price)
    if kind not in ("buy", "sell", "dividend", "deposit", "withdraw"):
        raise ValueError("نوع العملية غير معروف: %s" % kind)
    if kind == "sell":
        held = holdings(pf).get(ticker.upper(), {}).get("qty", 0)
        if qty > held + 1e-9:
            raise ValueError("مش ممكن تبيع %g سهم من %s، اللي معاك %g بس" % (qty, ticker, held))
    gross = qty * price
    fee = round(gross * fee_pct / 100, 2) if kind in ("buy", "sell") else 0.0
    tx = {"id": uuid.uuid4().hex[:8], "type": kind, "ticker": ticker.upper() if ticker else "",
          "qty": qty, "price": price, "fee": fee, "date": date, "note": note}
    pf["transactions"].append(tx)
    if kind == "buy":
        pf["cash"] = round(pf.get("cash", 0) - gross - fee, 2)
    elif kind == "sell":
        pf["cash"] = round(pf.get("cash", 0) + gross - fee, 2)
    elif kind == "dividend":
        pf["cash"] = round(pf.get("cash", 0) + gross, 2)
    elif kind == "deposit":
        pf["cash"] = round(pf.get("cash", 0) + price, 2)
    elif kind == "withdraw":
        pf["cash"] = round(pf.get("cash", 0) - price, 2)
    save_pf(pf)
    return tx


def holdings(pf=None):
    """{ticker: {qty, avg_cost, cost, realized, dividends}} using average cost."""
    pf = pf or load_pf()
    h = {}
    for tx in sorted(pf["transactions"], key=lambda t: t["date"]):
        t = tx["ticker"]
        if not t:
            continue
        p = h.setdefault(t, {"qty": 0.0, "cost": 0.0, "realized": 0.0, "dividends": 0.0})
        if tx["type"] == "buy":
            p["qty"] += tx["qty"]
            p["cost"] += tx["qty"] * tx["price"] + tx["fee"]
        elif tx["type"] == "sell" and p["qty"] > 0:
            avg = p["cost"] / p["qty"]
            p["realized"] += tx["qty"] * (tx["price"] - avg) - tx["fee"]
            p["cost"] -= avg * tx["qty"]
            p["qty"] -= tx["qty"]
        elif tx["type"] == "dividend":
            p["dividends"] += tx["qty"] * tx["price"]
    for p in h.values():
        p["avg_cost"] = p["cost"] / p["qty"] if p["qty"] > 1e-9 else 0.0
    return h


def valuation(prices, sectors=None):
    """Holdings marked to the latest close. prices: {ticker: price}."""
    pf = load_pf()
    rows, total_mv, total_cost, realized, divs = [], 0.0, 0.0, 0.0, 0.0
    for t, p in sorted(holdings(pf).items()):
        realized += p["realized"]
        divs += p["dividends"]
        if p["qty"] <= 1e-9:
            continue
        px = prices.get(t)
        mv = p["qty"] * px if px else None
        rows.append({"ticker": t, "qty": p["qty"], "avg_cost": round(p["avg_cost"], 4),
                     "cost": round(p["cost"], 2), "price": px,
                     "value": round(mv, 2) if mv is not None else None,
                     "pnl": round(mv - p["cost"], 2) if mv is not None else None,
                     "pnl_pct": round((mv / p["cost"] - 1) * 100, 2) if mv and p["cost"] else None,
                     "sector": (sectors or {}).get(t, "")})
        total_cost += p["cost"]
        total_mv += mv or 0
    cash = pf.get("cash", 0.0)
    equity = total_mv + cash
    for r in rows:
        r["weight_pct"] = round(r["value"] / equity * 100, 2) if r["value"] and equity else None
    by_sector = {}
    for r in rows:
        by_sector[r["sector"] or "أخرى"] = by_sector.get(r["sector"] or "أخرى", 0) + (r["value"] or 0)
    return {"rows": rows, "cash": round(cash, 2), "market_value": round(total_mv, 2),
            "cost": round(total_cost, 2), "unrealized": round(total_mv - total_cost, 2),
            "unrealized_pct": round((total_mv / total_cost - 1) * 100, 2) if total_cost else None,
            "realized": round(realized, 2), "dividends": round(divs, 2), "equity": round(equity, 2),
            "by_sector": {k: round(v, 2) for k, v in sorted(by_sector.items(), key=lambda x: -x[1])},
            "transactions": len(pf["transactions"])}


# ---------------------------------------------------------------- alerts

ALERT_TYPES = {
    "above": "السعر فوق",
    "below": "السعر تحت",
    "pct_up": "صعود يومي أكبر من %",
    "pct_down": "هبوط يومي أكبر من %",
    "rsi_below": "RSI تحت",
    "rsi_above": "RSI فوق",
    "setup": "ظهور إعداد فني",
}


def load_alerts():
    return common.read_json(AL(), {"rules": []})


def add_alert(ticker, kind, value=None, note=""):
    if kind not in ALERT_TYPES:
        raise ValueError("نوع التنبيه غير معروف: %s (المتاح: %s)" % (kind, ", ".join(ALERT_TYPES)))
    al = load_alerts()
    rule = {"id": uuid.uuid4().hex[:6], "ticker": ticker.upper(), "type": kind,
            "value": value, "note": note, "active": True, "last_fired": None}
    al["rules"].append(rule)
    common.write_json(AL(), al)
    return rule


def remove_alert(rule_id):
    al = load_alerts()
    n = len(al["rules"])
    al["rules"] = [r for r in al["rules"] if r["id"] != rule_id]
    common.write_json(AL(), al)
    return n != len(al["rules"])


def check_alerts(analyses, today):
    """Rules that fire on the latest bar. Each rule fires at most once per
    trading day; price-level rules (above/below) then switch off until
    re-armed with `alerts rearm`."""
    al = load_alerts()
    fired = []
    for r in al["rules"]:
        if not r.get("active", True) or r.get("last_fired") == today:
            continue
        a = analyses.get(r["ticker"])
        if not a:
            continue
        v = r.get("value")
        hit, msg = False, ""
        if r["type"] == "above" and a["high"] >= float(v):
            hit, msg = True, "وصل %.3f (الحد %.3f)" % (a["high"], float(v))
        elif r["type"] == "below" and a["low"] <= float(v):
            hit, msg = True, "نزل لـ %.3f (الحد %.3f)" % (a["low"], float(v))
        elif r["type"] == "pct_up" and a["chg_pct"] >= float(v):
            hit, msg = True, "صاعد %+.2f%% النهارده" % a["chg_pct"]
        elif r["type"] == "pct_down" and a["chg_pct"] <= -abs(float(v)):
            hit, msg = True, "نازل %+.2f%% النهارده" % a["chg_pct"]
        elif r["type"] == "rsi_below" and a["rsi"] is not None and a["rsi"] < float(v):
            hit, msg = True, "RSI = %.1f" % a["rsi"]
        elif r["type"] == "rsi_above" and a["rsi"] is not None and a["rsi"] > float(v):
            hit, msg = True, "RSI = %.1f" % a["rsi"]
        elif r["type"] == "setup":
            want = v or None
            got = [s for s in a["setups"] if want in (None, "", s)]
            if got:
                from .analysis import SETUPS
                hit, msg = True, "، ".join(SETUPS[s][0] for s in got)
        if hit:
            r["last_fired"] = today
            if r["type"] in ("above", "below"):
                r["active"] = False
            fired.append({**r, "message": msg, "price": a["price"]})
    common.write_json(AL(), al)
    return fired
