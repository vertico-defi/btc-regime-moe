from pathlib import Path
import tempfile
import json
import unittest
import sqlite3

from frozen import call,features
from monitor import Journal, fingerprint, dump, SUB, URL
from stream import Engine, DemoModels, Tape, parse_book, WARM

def book(t=1000,uid=7):
    return dict(channel="spot.order_book",event="update",result=dict(s="BTC_USDT",
                t=t,lastUpdateId=uid,l="5",bids=[["98","2"]],asks=[["102","1"]]))
def q(t):
    return dict(t=t-45,recv=t-1,id=t,bid="98",ask="102",mid="100")
def prepare():
    # Build exactly one continuously valid lookback at one minute boundary.
    class Empty:
        arms=()
        seeds=()
    end=3600000
    e=Engine(DemoModels(),mode="DEMO")
    accounts=e.accounts
    e.accounts={}
    for t in range(end-1800000,end,100):
        decision,events=e.tick(t,q(t))
        if decision is not None:
            raise AssertionError("early decision")
    e.accounts=accounts
    return e,end

class TestTape(unittest.TestCase):
    def test_only_public_channels(self):
        self.assertEqual(URL,"wss://api.gateio.ws/ws/v4/")
        self.assertEqual(SUB,dict(channel="spot.order_book",event="subscribe",payload=["BTC_USDT","5","100ms"]))
    def test_clock_and_staleness(self):
        a=Tape()
        a.accept(book(),1180)
        self.assertIsNone(a.at(1100))
        self.assertEqual(a.at(1200)["mid"],"100")
        self.assertEqual(a.at(3000)["t"],1000)
        self.assertIsNone(a.at(3100))
        a.accept(book(3500,8),3300)
        self.assertIsNone(a.at(3500))
        self.assertEqual(a.rejected,1)
    def test_dup_and_reordered_and_gap(self):
        a=Tape()
        a.accept(book(),1110)
        a.accept(book(),1190)
        a.accept(book(999,6),1200)
        self.assertEqual(a.at(1200)['recv'],1110)
        self.assertEqual(a.rejected,1)
        a.invalidate(1210,"NETWORK")
        self.assertIsNone(a.at(1300))
    def test_malformed(self):
        for k,bad in [('s','ETH_USDT'),('l','3'),('bids',[]),('asks',[["98","8"]]),
                      ('bids',[["NaN","1"]]),('bids',[["90","0"]]),('bids',[["90","1"],["91","1"]])]:
            b=book()
            b['result'][k]=bad
            with self.assertRaises(ValueError):
                parse_book(b,1100)
    def test_future_information_rejected(self):
        e=Engine(None)
        with self.assertRaises(ValueError):
            e.tick(900,q(1000))
        with self.assertRaises(ValueError):
            e.tick(3100,q(1000))

class TestClock(unittest.TestCase):
    def test_thresholds(self):
        for b,p,side in [(.2,.55,1),(.2,.45,-1),(.199,.9,0),(.3,.5,0)]:
            self.assertEqual(call(b,p,.2)[0],side)
        self.assertEqual(features([1]*31)["T"],0)
    def test_minute_and_state(self):
        e,t=prepare()
        decision,events=e.tick(t,q(t),wall=lambda:t+10)
        self.assertTrue(decision['on_time'])
        self.assertEqual(e.streak,WARM)
        self.assertEqual(len(decision["forecasts"]),18)
        for f in e.pred.values():
            self.assertAlmostEqual(f["up"]+f["down"]+f["neither"],1.)
        self.assertTrue(all(v.position==0 for v in e.accounts.values()))
        act,events=e.tick(t+100,q(t+100))
        self.assertIsNone(act)
        self.assertEqual({a.position for a in e.accounts.values()},{1,-1,0})
        e.tick(t+200,None)
        self.assertIsNone(e.f)
        self.assertEqual(e.streak,0)
        self.assertIsNone(e.accounts['N.42'].snapshot(None)['equity'])
        _,ev=e.tick(t+300,q(t+300))
        self.assertTrue(all(a.position==0 for a in e.accounts.values()))
        self.assertEqual(e.streak,1)
    def test_100ms_deadline(self):
        e,t=prepare()
        decision,events=e.tick(t,q(t),wall=lambda:t+100)
        self.assertFalse(decision["on_time"])
        self.assertFalse(events)
        self.assertFalse(any(a.pending_side for a in e.accounts.values()))
    def test_skip_resets(self):
        e,t=prepare()
        a,_=e.tick(t+100,q(t+100))
        self.assertIsNone(a)
        self.assertEqual((e.missed,e.streak),(1,1))
        self.assertEqual(len(e.minutes),0)
    def test_journal_crash_and_lock(self):
        e,t=prepare()
        tape=Tape()
        with tempfile.TemporaryDirectory() as tmp:
            signature=dict(test="synthetic fixture")
            j=Journal(tmp,signature)
            with self.assertRaises(RuntimeError):
                Journal(tmp,signature)
            act,ev=e.tick(t,q(t))
            j.record(e,tape,act,ev)
            act,ev=e.tick(t+100,q(t+100))
            j.record(e,tape,act,ev)
            act,ev=e.tick(t+200,q(t+200))
            j.record(e,tape,act,ev)
            j.close() # rollback any uncommitted grid writes
            with self.assertRaises(ValueError):
                Journal(tmp,dict(test="other configuration"))
            j=Journal(tmp,signature)
            try:
                self.assertEqual(j.restored["t"],t+100)
                self.assertEqual(j.db.execute("SELECT COUNT(*) FROM minutes").fetchone()[0],1)
                other=Engine(DemoModels(),restored=j.restored,mode="DEMO")
                self.assertEqual(other.accounts["N.42"].position,1)
                act,ev=other.tick(t+900,q(t+900))
                self.assertTrue(any(x.get("reason")=="gap" for x in ev))
                j.record(other,tape,act,ev,force=True)
                self.assertEqual(other.streak,1)
                self.assertEqual(other.accounts["N.42"].position,0)
                self.assertEqual(j.db.execute("PRAGMA quick_check").fetchone()[0],"ok")
            finally:
                j.close()


class TestBoundedReference(unittest.TestCase):
    def test_forbidden_times_rejected_before_io(self):
        from frozen import historical_features
        for ts in (1767225600000,1767225600001,1735689599900):
            with self.assertRaises(ValueError):
                historical_features(None, ts)

    def test_endpoints_and_validity(self):
        import math
        import statistics
        from unittest.mock import MagicMock
        from frozen import historical_features
        import numpy as np
        path=MagicMock()
        handle=path.open.return_value.__enter__.return_value
        p=[100+.1*i for i in range(30)]+[102.6]
        array=np.ones(18001,dtype='<f8')
        array[::600]=p
        handle.read.return_value=array.tobytes()
        got=historical_features(path,1735689600000)
        x=list(map(math.log,p))
        v=statistics.pstdev([b-a for a,b in zip(x,x[1:])])
        z=(x[-1]-statistics.mean(x[:-1]))/statistics.pstdev(x[:-1])
        self.assertAlmostEqual(got['log_v'],math.log(v))
        self.assertAlmostEqual(got['T'],(x[-1]-x[-6])/(math.sqrt(5)*v))
        self.assertAlmostEqual(got['Z'],z)
        self.assertAlmostEqual(got['J'],(x[-1]-x[-2])/v)
        self.assertEqual((got['D'],got['I']),(1,1))
        self.assertAlmostEqual(got['R'],-z)
        handle.read.assert_called_once_with(18001*8)
        array[124]=math.nan
        handle.read.return_value=array.tobytes()
        with self.assertRaises(ValueError):
            historical_features(path,1735689600000)

