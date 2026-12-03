"""Offline tests: run with  python3 -m unittest discover -s egx/tests -v"""
import math
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp(prefix="egx-test-")
os.environ["EGX_DATA_DIR"] = os.path.join(TMP, "data")
os.environ["EGX_USER_DIR"] = os.path.join(TMP, "user")
sys.path.insert(0, os.path.dirname(HERE))

from egxlib import analysis, common, data, indicators as ind, market, portfolio  # noqa: E402


def bars(closes, start="2025-01-05", vol=1_000_000):
    import datetime as dt
    d0 = dt.date.fromisoformat(start)
    days, d = [], d0
    while len(days) < len(closes):
        if d.weekday() in (6, 0, 1, 2, 3):
            days.append(d.isoformat())
        d += dt.timedelta(days=1)
    return {"d": days, "o": list(closes), "h": [c * 1.01 for c in closes], "l": [c * 0.99 for c in closes],
            "c": list(closes), "v": [vol] * len(closes)}


class Indicators(unittest.TestCase):
    def test_sma(self):
        self.assertEqual(ind.sma([1, 2, 3, 4], 2), [None, 1.5, 2.5, 3.5])

    def test_rsi_bounds(self):
        up = ind.rsi([float(i) for i in range(1, 40)])
        self.assertEqual(up[-1], 100.0)
        mixed = ind.rsi([10 + math.sin(i) for i in range(60)])
        self.assertTrue(all(0 <= x <= 100 for x in mixed if x is not None))

    def test_atr_constant_range(self):
        c = [100.0] * 30
        a = ind.atr([101.0] * 30, [99.0] * 30, c, 14)
        self.assertAlmostEqual(a[-1], 2.0)


class Setups(unittest.TestCase):
    def test_breakout_and_breakdown(self):
        c = [100.0] * 40 + [110.0]
        s = analysis.Series(bars(c))
        self.assertIn("breakout_20d", analysis.setups_at(s, s.n - 1))
        c = [100.0] * 40 + [90.0]
        s = analysis.Series(bars(c))
        self.assertIn("breakdown_20d", analysis.setups_at(s, s.n - 1))

    def test_no_lookahead(self):
        c = [100.0] * 40 + [110.0] + [50.0] * 5
        s = analysis.Series(bars(c))
        self.assertIn("breakout_20d", analysis.setups_at(s, 40))


class Simulation(unittest.TestCase):
    def test_reproducible_and_ordered(self):
        c = [100 * math.exp(0.001 * i + 0.02 * math.sin(i * 1.7)) for i in range(300)]
        a = analysis.simulate(c, paths=500, seed=3)
        b = analysis.simulate(c, paths=500, seed=3)
        self.assertEqual(a["horizons"], b["horizons"])
        h = a["horizons"]["20"]
        self.assertTrue(h["p5"] <= h["p25"] <= h["p50"] <= h["p75"] <= h["p95"])
        self.assertEqual(len(a["bands"]), 20)

    def test_too_short(self):
        self.assertIsNone(analysis.simulate([100.0] * 30))


class Plan(unittest.TestCase):
    def test_size_bound_by_risk(self):
        a = {"price": 100.0, "atr": 2.0, "sma50": 95.0, "levels": {"support": [96.0], "resistance": [110.0]}}
        p = analysis.trade_plan(a, 100000, 1.0, 50, 0.0, "atr")
        self.assertEqual(p["stop"], 96.0)
        self.assertEqual(p["shares"], 250)  # 1,000 risk / 4 a share
        self.assertEqual(p["targets"][0]["price"], 104.0)
        self.assertEqual(p["limited_by"], "المخاطرة")

    def test_cap_and_bad_stop(self):
        a = {"price": 100.0, "atr": 0.1, "sma50": None, "levels": {"support": [], "resistance": []}}
        p = analysis.trade_plan(a, 100000, 1.0, 10, 0.0, "atr")
        self.assertEqual(p["shares"], 100)  # 10% of 100k / 100
        self.assertIn("error", analysis.trade_plan(a, 100000, 1, 10, 0, "price", 105))


class Portfolio(unittest.TestCase):
    def setUp(self):
        for f in ("portfolio.json", "alerts.json"):
            try:
                os.remove(os.path.join(common.USER_DIR, f))
            except FileNotFoundError:
                pass

    def test_average_cost_and_realized(self):
        portfolio.add_tx("deposit", "", 1, 10000, "2026-01-01", 0)
        portfolio.add_tx("buy", "COMI", 100, 10, "2026-01-02", 0)
        portfolio.add_tx("buy", "COMI", 100, 20, "2026-01-03", 0)
        portfolio.add_tx("sell", "COMI", 50, 30, "2026-01-04", 0)
        h = portfolio.holdings()["COMI"]
        self.assertAlmostEqual(h["qty"], 150)
        self.assertAlmostEqual(h["avg_cost"], 15)
        self.assertAlmostEqual(h["realized"], 750)
        v = portfolio.valuation({"COMI": 20})
        self.assertAlmostEqual(v["cash"], 10000 - 1000 - 2000 + 1500)
        self.assertAlmostEqual(v["unrealized"], 750)
        with self.assertRaises(ValueError):
            portfolio.add_tx("sell", "COMI", 1000, 1, "2026-01-05", 0)

    def test_alerts_fire_once(self):
        portfolio.add_alert("COMI", "above", 100)
        a = {"COMI": {"high": 101, "low": 99, "price": 100.5, "chg_pct": 1, "rsi": 50, "setups": []}}
        self.assertEqual(len(portfolio.check_alerts(a, "2026-01-01")), 1)
        self.assertEqual(len(portfolio.check_alerts(a, "2026-01-02")), 0)  # price alert switches off


class MarketPass(unittest.TestCase):
    def test_composite_and_breadth(self):
        for k, t in enumerate(["COMI", "TMGH", "ETEL", "SWDY", "EAST", "ABUK"]):
            c = [50 + k + 0.1 * i + math.sin(i / 3 + k) for i in range(260)]
            data.save({"ticker": t, "name_en": t, "bars": bars(c, vol=2_000_000)})
        m = market.run(["COMI", "TMGH", "ETEL", "SWDY", "EAST", "ABUK"], common.load_config())
        self.assertEqual(m["breadth"]["stocks"], 6)
        self.assertIsNotNone(m["index"])
        self.assertEqual(len(m["index"]["members"]), 6)
        for a in m["analyses"].values():
            self.assertTrue(0 <= a["score"] <= 100)


class Session(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(data.session_state(common.now_cairo("2026-12-04 11:00"))[0], "closed")  # Friday
        self.assertEqual(data.session_state(common.now_cairo("2026-12-03 11:00"))[0], "open")
        self.assertEqual(data.session_state(common.now_cairo("2026-12-03 09:00"))[0], "pre")
        self.assertEqual(data.session_state(common.now_cairo("2026-12-03 15:00"))[0], "closed")


if __name__ == "__main__":
    unittest.main()
