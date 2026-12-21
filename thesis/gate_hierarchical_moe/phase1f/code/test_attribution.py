"""Small deterministic tests without market data or learned components."""
import copy
from itertools import product
from pathlib import Path
import tempfile
import unittest
import numpy as np
import pandas as pd
from attribution import Attribution, ARMS, CELLS


def fixture(cell="11"):
    start, n = 1672531200000, 30
    t = start + np.arange(n)*60000
    slots = t // 100
    end = start + n*60000
    B = np.full(n, .10)
    B[7] = .10 if cell[0] == "1" else .09
    B[9] = 0.
    group = np.full(n, 2, dtype=np.int8)
    group[[0,10,11,12]] = [4,0,3,1]
    obs = np.ones(n, dtype=bool)
    obs[1] = False
    y = np.zeros(n, dtype=int)
    y[[0,1,3,5,7,8,29]] = [1,1,2,2,1,2,1]
    ac, tr = {}, {}
    for arm in ARMS:
        p = np.full(n, .5)
        p[[1,2,3,5,6,7,8,9,29]] = [.55,.55,.55 if arm=="P2" else .54,.45,.6,.6,
                                      .55 if cell[1]=="1" else .54,.6,.6]
        if arm == "Q":
            p[0] = .6
        scheduled = t + 600200 < end
        flat = np.ones(n, dtype=bool)
        position = np.zeros(n, dtype=np.int8)
        pending = np.zeros(n, dtype=np.int8)
        orders = np.zeros(n, dtype=bool)
        events, trades, wealth = [], [], 1.
        for j in range(n):
            side = 1 if p[j] >= .55 else -1 if p[j] <= .45 else 0
            if not (side and flat[j] and scheduled[j] and B[j] >= .10):
                continue
            orders[j], pending[j] = True, 1
            es = int(slots[j] + 1)
            if j == 6:
                events.append((es, "cancel_entry"))
                continue
            xs = int(slots[2]) + j if j in (0,1) else es + 90
            reason = "gap" if j == 5 else "hit"
            position[(es <= slots) & (slots < xs)] = side
            flat[(es <= slots) & (slots <= xs)] = False
            if reason != "gap":
                pending[slots == xs-1] = 2
            ret = side * .01
            trades.append(dict(entry_slot=es, exit_slot=xs, side=side, entry_price=100.,
                               exit_price=101., reason=reason, pnl=wealth*ret,
                               entry_equity=wealth, **{"return":ret}))
            wealth *= 1 + ret
        ac[arm] = dict(start=start, end=end, trades=trades, events=events, equity=wealth, complete=True)
        tr[arm] = dict(timestamp=t, B=B, direction=p, scheduled=scheduled, flat_opportunity=flat,
                       position=position, order=orders, pending=pending, group=group)
    return ac, tr, .1, y, obs


class TestAttribution(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.agg = Attribution(self.out)

    def test_difference_decomposition(self):
        self.agg.add(1,42,"11",*fixture())
        result = self.agg.summaries[0]
        self.assertEqual(result["common"],3)
        self.assertEqual(result["right_only_outside"],1)
        self.assertEqual(result["left_only_D"],1)
        self.assertAlmostEqual(result["total_log_difference"],0.)
        self.assertAlmostEqual(result["net_D_log"],np.log1p(.01))
        self.assertEqual(self.agg.summaries[1]["left_only_D"],1)
        self.assertTrue(any(row["counterpart_screen"]=="direction_block" for row in self.agg.trades))
        self.assertTrue(any(row["counterpart_state"]=="occupied" for row in self.agg.trades))
        row = next(r for r in self.agg.entries if r["arm"]=="QD" and r["group"]==-1)
        self.assertEqual(row["orders"],5)
        self.assertEqual(row["cancels"],1)
        self.assertEqual(row["exposure_decision_minutes"],1)
        self.assertEqual(row["all_scheduled_minutes"],30)
        self.assertEqual(row["calendar_allowed_minutes"],20)
        self.assertEqual(row["both_pass"]-row["both_pass_post"],1)

    def test_full_fixture_and_matching_hits(self):
        for f, s, cell in product((1,2,3),(42,43,44),CELLS):
            self.agg.add(f,s,cell,*fixture(cell))
        means = self.agg.finish(check_reference=False)
        self.assertEqual(len(means),8)
        changes = pd.read_csv(self.out / "transitions.csv", dtype={"from_cell":str,"to_cell":str})
        whole = changes[(changes.group==-1) & (changes.guard=="post")]
        self.assertTrue((whole.gained==1).all() and (whole.lost==0).all())
        scores = pd.read_csv(self.out / "forecast_scores.csv",dtype={"cell":str})
        selected = scores[scores.subset=="B_pass"]
        self.assertTrue((selected.censored==1).all())
        self.assertTrue((selected[selected.cell.isin(["10","11"])].hits==6).all())
        self.assertTrue((selected[selected.cell.isin(["00","01"])].hits==5).all())
        self.assertTrue((selected.groupby(["fold","seed",selected.cell.str[0]]).hits.nunique()==1).all())
        base = means[(means.contrast=="QD-Q") & (means.cell=="11")].iloc[0]
        self.assertEqual(base.common,27)
        self.assertAlmostEqual(base.net_D_log,3*np.log1p(.01))
        self.assertEqual(base.right_only_outside,9)

    def test_live_simulator_schema_closing_and_pending(self):
        from engine import make
        lo = 1672531200000
        hi = lo + 86400000
        t = lo + np.arange(6) * 60000
        # Both Q-only entries are outside D. On the next D opportunity Q is
        # first closing on that tick, then waiting for the exit one tick later.
        outside = np.array([True,False,False,True,False,False])
        grid = np.full(864000, 100.)
        grid[599:601] = 101.
        grid[2400:2402] = 101.
        grid[659:661] = 99.
        grid[2460:2462] = 99.
        p = np.full((len(t), 5), .5)
        p[[0,1,3,4], 3] = .55
        p[[1,4], 2] = .55
        p[[1,4], 4] = .55
        directions = {"timestamp":t, "raw":p, "D":~outside, "T":np.ones(len(t)),
                      "Z":np.where(outside,-1.,1.), "low":outside}
        breakout = {"timestamp":t, "raw":np.full(len(t),.1)}
        ac, tr = {}, {}
        for arm in ARMS:
            ac[arm],tr[arm] = make(1,42,"00",arm,directions,breakout,grid,.1,None,lo,hi,hi)
        self.agg.add(1,42,"00",ac,tr,.1,np.zeros(len(t)),np.ones(len(t),dtype=bool))
        states = {row["counterpart_state"] for row in self.agg.trades if row["category"]=="left_only_D"}
        self.assertEqual(states, {"pending_exit","closing_tick"})
        self.assertEqual(self.agg.summaries[0]["right_only_outside"], 2)

    def test_invalid_or_duplicate_fill_fails(self):
        for damage in ("duplicate", "mismatched_price", "mismatched_reason"):
            ac, tr, *rest = fixture()
            x = ac["P2"]["trades"][-1]
            if damage=="duplicate":
                ac["P2"]["trades"].append(copy.copy(x))
            elif damage=="mismatched_price":
                x["entry_price"],x["exit_price"] = 200.,202.
            else:
                x["reason"] = "gap"
            with self.assertRaises(ValueError):
                Attribution(self.out).add(1,42,"11",ac,tr,*rest)

    def test_direction_rule(self):
        ac, tr, *rest = fixture()
        tr["QD"]["direction"][0] = .55
        with self.assertRaisesRegex(ValueError, "QD rule"):
            self.agg.add(1,42,"11",ac,tr,*rest)

    def test_bad_mask_and_swapped_calibration(self):
        self.agg.add(1,42,"00",*fixture("00"))
        with self.assertRaisesRegex(ValueError, "inconsistent B probability"):
            self.agg.add(1,42,"01",*fixture("11"))
        ac, tr, cutoff, labels, observed = fixture("10")
        labels[0] = 2
        with self.assertRaisesRegex(ValueError, "across cells"):
            self.agg.add(1,42,"10",ac,tr,cutoff,labels,observed)

    def test_unavailable_evidence(self):
        self.agg.add(1,42,"00",*fixture("00"))
        with self.assertRaisesRegex(ValueError,"108"):
            self.agg.finish()


if __name__ == "__main__":
    unittest.main()
