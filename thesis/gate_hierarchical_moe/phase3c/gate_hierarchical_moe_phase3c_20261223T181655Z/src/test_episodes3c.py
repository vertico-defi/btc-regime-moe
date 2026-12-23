"""Small synthetic clocks only. The reference builder is an order-by-order loop."""
import csv
import gzip
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np

import episodes3c as ep


START = 1672531200000
END = START + ep.DAY
TRADE = [("index", "i8"), ("side", "i1"), ("entry", "i8"), ("exit", "i8"),
         ("reason", "U8"), ("ret", "f8"), ("gap_ms", "i8")]


def fixture():
    # t0 is dropped at p20, allowing t1 and t3. t1 exits exactly at
    # t2, so t2 still cannot submit. t12 is an unfilled divergence.
    t = START + np.arange(30, dtype=np.int64)*60000
    B = np.array([.18, .4, .4, .4] + [.02]*7 + [.6, .18, .03, .4, .03, .4] + [.02]*13)
    labels = np.zeros(len(t), dtype="i1")
    labels[[1, 11, 14]] = 1
    labels[[2, 3]] = 2
    labels[[12, 16]] = -1
    cases = {0: (600200, "timeout", -.002, 0), 1: (60000, "hit", .006, 0),
             2: (10000, "hit", -.005, 0), 3: (445000, "hit", -.004, 0),
             11: (2000, "hit", .005, 0), 14: (5000, "gap", -.001, 3100),
             16: (2600, "gap", .002, 2000)}
    accounts = {}
    for arm in ep.ARMS + ("Aj_eq", "Nj_eq"):
        for z in ("native",) + (() if "_eq" in arm else ep.FIXED):
            side = np.zeros(len(t), dtype="i1")
            if arm in ("N", "F", "Nj"):
                side[[0, 1, 11, 12, 14, 16]] = 1
                side[[2, 3]] = -1
            if arm == "A":
                side[0], side[11] = -1, 1
            cutoff = .15 if z == "native" else int(z[1:])/100
            c = side * (B >= cutoff)
            available = np.zeros(len(t), bool)
            trades = []
            release, terminal = 0, 1.
            for i, minute in enumerate(t):
                available[i] = minute > release
                if not available[i] or c[i] == 0:
                    continue
                if i == 12:
                    release = minute + 100
                    continue
                ms, reason, raw, gap = cases[i]
                release = minute + ms
                trades.append((i, c[i], minute+100, release, reason, c[i]*raw, gap))
                terminal *= 1 + c[i]*raw
            accounts[arm+"@"+z] = dict(calls=c, available=available,
                                         trades=np.array(trades, dtype=TRADE), terminal=terminal)
    return t, B, .15, np.ones(len(t), dtype=bool), labels, accounts, START, END


class EpisodesTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.out = Path(d.name) / "diagnostics"
        self.data = fixture()
        self.accounts = self.data[5]

    def read(self, table, **where):
        with (self.out / (table + ".csv")).open(newline="") as src:
            return [r for r in csv.DictReader(src) if all(r[k] == v for k, v in where.items())]

    def test_partition(self):
        n = ep.analyze(self.out, *self.data)
        self.assertEqual(n, dict(policy_exposure=44, exit_classes=44*3*3, outcome_classes=44*3*4,
                                 pair_calls=7*2*9, entry_matching=43, entry_contributions=43*8,
                                 episode_summary=6, episode_direction=36))
        x, = self.read("policy_exposure", policy="N@native")
        self.assertEqual((x["orders"], x["cancellations"], x["fills"]), ("5", "1", "4"))
        self.assertEqual((x["hit"], x["favorable"], x["gap"], x["censored"]), ("1", "2", "2", "1"))
        self.assertAlmostEqual(float(x["hit_rate"]), 2/3)
        self.assertAlmostEqual(float(x["timeout_exposure_share"]), 600100/(600100+1900+4900+2500))
        self.assertEqual(x["gap_ms"], "5100")
        for table in ("exit_classes", "outcome_classes"):
            rows = self.read(table, side="all", policy="N@native")
            self.assertEqual(sum(int(v["count"]) for v in rows), 4)
            self.assertAlmostEqual(sum(float(v["log_growth"]) for v in rows), float(x["log_growth"]))
        y, = self.read("outcome_classes", policy="N@native", side="all", category="neither")
        self.assertAlmostEqual(float(y["mean_return"]), -.002)

    def test_episodes_include_replacements_and_cancel(self):
        ep.analyze(self.out, *self.data)
        pair = dict(left="N@p20", right="N@native")
        summary, = self.read("episode_summary", **pair)
        self.assertEqual((summary["episodes"], summary["zero"], summary["unclosed"]), ("2", "1", "0"))
        self.assertEqual(summary["left_later_fills"], "2")
        self.assertEqual(summary["right_canceled"], "1")
        self.assertAlmostEqual(float(summary["timeout_delta"]), -math.log1p(-.002))
        self.assertAlmostEqual(float(summary["hit_delta"]), math.log1p(.006)+math.log1p(.004))
        self.assertAlmostEqual(float(summary["log_growth_delta"]),
                               math.log(self.accounts["N@p20"]["terminal"]/self.accounts["N@native"]["terminal"]))
        with gzip.open(self.out.parent/"private_episodes"/"N@p20__N@native.csv.gz", "rt") as src:
            first, last = csv.DictReader(src)
        self.assertEqual(int(first["duration_ms"]), 625000)
        self.assertEqual(int(first["left_blocked"]), 1)
        self.assertEqual(int(last["duration_ms"]), 100)
        self.assertAlmostEqual(float(last["b"]), .18)
        self.assertEqual((last["left_tau"], last["right_tau"]), ("0.2", "0.15"))
        match, = self.read("entry_matching", **pair)
        self.assertEqual((match["matched"], match["left_only"], match["right_only"]), ("3", "2", "1"))
        self.assertEqual((match["left_blocked_other"], match["right_direct_only"]), ("2", "1"))
        self.assertAlmostEqual(float(match["jaccard"]), .5)
        self.assertAlmostEqual(float(match["state_share"]), 2/3)

    def test_opposite_and_empty(self):
        ep.analyze(self.out, *self.data)
        match, = self.read("entry_matching", left="N@native", right="A@native")
        self.assertEqual((match["matched"], match["opposite"], match["right_slot_only"]), ("1", "1", "0"))
        self.assertEqual(match["right_only"], "1")
        self.assertAlmostEqual(float(match["jaccard"]), 1/5)
        same, = self.read("episode_summary", left="N@native", right="F@native")
        self.assertEqual(same["episodes"], "0")
        empty, = self.read("entry_matching", left="Aj@native", right="Aj_eq@native")
        self.assertTrue(math.isnan(float(empty["jaccard"])))
        self.assertEqual(empty["empty_union"], "1")

    def test_reject_bad_inputs(self):
        def bad(index, update, message):
            x = list(fixture())
            x[index] = update(x[index])
            with self.assertRaisesRegex(ValueError, message):
                ep.analyze(self.out, *x)
        bad(0, lambda v: np.roll(v, 1), "clock")
        bad(7, lambda v: ep.STOP+1, "boundary")
        bad(5, lambda v: {k: a for k, a in v.items() if not k.startswith("Nj")}, "registry")
        self.accounts["N@native"]["available"][1] = True
        with self.assertRaisesRegex(ValueError, "availability"):
            ep.analyze(self.out, *self.data)
        self.accounts["N@native"]["available"][1] = False
        self.accounts["N@native"]["terminal"] += .001
        with self.assertRaisesRegex(ValueError, "reconciliation"):
            ep.analyze(self.out, *self.data)

    def test_review_without_private_ledgers(self):
        n = ep.analyze(self.out, *self.data)
        self.assertEqual(ep.verify_tables(self.out), n)
        path = self.out / "episode_summary.csv"
        rows = path.read_text().splitlines()
        values = rows[1].split(",")
        values[rows[0].split(",").index("log_growth_delta")] = "20"
        rows[1] = ",".join(values)
        path.write_text("\n".join(rows)+"\n")
        with self.assertRaisesRegex(ValueError, "episode delta"):
            ep.verify_tables(self.out)

    def test_same_call_different_executions_rejected(self):
        a = self.accounts["F@native"]
        a["trades"]["ret"][0] += .001
        a["terminal"] = np.prod(1 + a["trades"]["ret"])
        with self.assertRaisesRegex(ValueError, "payoff"):
            ep.analyze(self.out, *self.data)

    def test_cutoff_cannot_change_direction(self):
        # A canceled order has no ledger row, so this is not caught by the
        # fill, exit or accounting checks. The fixed forecast guard must fail.
        self.accounts["N@p10"]["calls"][12] *= -1
        with self.assertRaisesRegex(ValueError, "direction changed"):
            ep.analyze(self.out, *self.data)


if __name__ == "__main__":
    unittest.main()
