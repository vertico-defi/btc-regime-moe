import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
"""Offline account regression tests, no network or market data."""
from decimal import Decimal
import json
import unittest

from account import Account, HORIZON


def restored(a):
    return Account.from_dict(json.loads(json.dumps(a.to_dict(), allow_nan=False)))


def entered(side=1, anchor=100):
    a = Account()
    a.step(0, 100, side)
    a.step(100, anchor)
    return a


class TestAccount(unittest.TestCase):
    def test_fill_price_sizing_and_overshoot(self):
        a = Account(10000)
        self.assertEqual(a.step(0, 99, 1)[0]["due_ms"], 100)
        self.assertEqual(a.snapshot(99)["position"], 0)
        self.assertEqual(a.step(100, 100, -1)[0]["side"], 1)
        self.assertEqual(a.qty, 100)
        self.assertEqual(a.step(200, 100.25, -1), [])
        mark = a.snapshot(100.25)
        self.assertEqual((mark["equity"], mark["cash"], mark["unrealized"]), (10025,10000,25))
        self.assertEqual(a.step(300,100.5)[0]["reason"], "hit")
        self.assertEqual(a.position,1)
        ev = a.step(400,100.75,-1)
        self.assertEqual(len(ev),1)
        self.assertEqual(ev[0]["event"],"exit")
        self.assertEqual(a.cash,10075)
        self.assertEqual(a.step(500,100),[])
        self.assertEqual((a.position,a.trades,a.turnover,a.pending_side),(0,1,2,0))
        a.step(600,101,-1)
        a.step(700,100)
        self.assertEqual(a.qty,-100.75)
        a.step(800,99.5)
        self.assertEqual(a.step(900,99)[0]["action"],"BUY COVER")
        self.assertEqual(a.cash,10075*1.01)
        self.assertEqual((a.trades,a.turnover),(2,4))

    def test_signals_and_invalid_ticks(self):
        for v in [None,False,float('nan'),float('inf'),0,-5,"bad"]:
            a = Account()
            self.assertEqual(a.step(0,v,-1),[])
            self.assertEqual(a.snapshot(v)["equity"],10000)
            self.assertEqual(a.step(100,100,0),[])
            a.step(200,100,-1)
            self.assertEqual(a.step(300,v)[0]["event"],"cancel_entry")
            self.assertEqual(a.step(400,100),[])
            self.assertEqual(a.turnover,0)
        a.step(500,100,1)
        self.assertEqual(a.step(800,101)[0]["t"],600)
        self.assertEqual(a.pending_side,0)

    def test_recovery_after_missing_or_skipped_slots(self):
        for side in [-1,1]:
            a = entered(side)
            self.assertEqual(a.step(200,None)[0]["event"],"gap_start")
            self.assertIsNone(a.snapshot(None)["equity"])
            self.assertIsNone(a.snapshot(None)["unrealized"])
            self.assertEqual(a.step(300,None),[])
            a = restored(a)
            ev = a.step(400,103,-side)
            self.assertEqual((len(ev),ev[0]["reason"],ev[0]["unmarked_slots"]),(1,"gap",2))
            self.assertEqual(a.cash,10000+300*side)
            self.assertEqual(a.pending_side,0)
            b = entered(side)
            self.assertEqual([x["event"] for x in b.step(400,103)],["gap_start","exit"])
            self.assertEqual(b.to_dict(),a.to_dict())

    def test_gap_overrides_pending_exit(self):
        a = entered()
        a.step(200,100.5)
        self.assertEqual(a.step(300,None)[0]["interrupted_exit"],"hit")
        self.assertEqual(a.step(400,98)[0]["reason"],"gap")
        self.assertEqual(a.cash,9800)
        self.assertAlmostEqual(a.max_drawdown,1-9800/10050)

    def test_decimal_crossing(self):
        a = entered(anchor="101.30")
        self.assertEqual(a.step(200,"101.806499999999999999"),[])
        self.assertEqual(a.step(300,Decimal("101.8065"))[0]["crossing"],1)
        b = entered(-1,anchor="101.30")
        self.assertEqual(b.step(200,"100.793500000000000001"),[])
        self.assertEqual(b.step(300,"100.7935")[0]["crossing"],-1)

    def test_expiry_and_hit_precedence(self):
        for mark,reason in [(100,"timeout"),(99.5,"hit")]:
            a=entered(-1)
            for t in range(200,HORIZON+100,100):
                self.assertEqual(a.step(t,100),[])
            self.assertEqual(a.step(HORIZON+100,mark)[0]["reason"],reason)
            self.assertEqual(a.step(HORIZON+200,100.1,1)[0]["reason"],reason)
            self.assertAlmostEqual(a.cash,9990)
            self.assertEqual(a.pending_side,0)

    def test_restart_at_every_slot(self):
        a,b = Account(),Account()
        rows = [(0,100,1),(100,101,None),(200,98,1),(300,97,-1),
                (400,99,-1),(500,100,None),(600,None,None),(900,98,None)]
        for row in rows:
            self.assertEqual(a.step(*row),b.step(*row))
            b=restored(b)
            self.assertEqual(a.to_dict(), b.to_dict())
            self.assertEqual(a.snapshot(row[1]), b.snapshot(row[1]))

    def test_invalid_input_and_stale_checkpoint(self):
        a = entered()
        for row in [(100,100),(0,101),(120,100),(200,100,-2),(200,100,True)]:
            with self.assertRaises(ValueError):
                a.step(*row)
        self.assertEqual(a.last_ms,100)
        for key in ["qty","entry","turnover","entry_text","version"]:
            state = a.to_dict()
            state[key] = 0
            with self.assertRaises(ValueError):
                Account.from_dict(state)

    def test_insolvent_short_halts(self):
        a = entered(-1)
        self.assertEqual(a.step(200,205)[0]["event"],"halt")
        self.assertEqual(a.snapshot(205)["equity"],-500)
        self.assertTrue(restored(a).halted)
        with self.assertRaises(RuntimeError):
            a.step(300,100,1)


if __name__=="__main__":
    unittest.main()
