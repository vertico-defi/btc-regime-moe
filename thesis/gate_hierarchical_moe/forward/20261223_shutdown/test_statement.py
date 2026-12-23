"""Small synthetic SQLite fixtures for the read-only statement."""
import json
import math
from pathlib import Path
import sqlite3
import statistics
import tempfile
import unittest

from account import Account
from statement import summarize, utc, DAY


class StatementTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.db=sqlite3.connect(self.root/"paper.sqlite3")
        self.addCleanup(self.db.close)
        self.db.executescript("""
        CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT NOT NULL);
        CREATE TABLE grid(t INTEGER PRIMARY KEY, exchange_ms INTEGER, receive_ms INTEGER,
                          book_id TEXT, bid TEXT, ask TEXT);
        CREATE TABLE events(t INTEGER,account TEXT,data TEXT NOT NULL);
        """)
        sig=dict(schema=1,mode="PAPER",fees=0,start=10000,arms=["N","F"],seeds=[42])
        self.set("signature",json.dumps(sig))
        self.set("first_decision_utc",utc(500))
        self.a={"N.42":Account(),"F.42":Account()}

    def set(self,k,v):
        self.db.execute("INSERT OR REPLACE INTO meta VALUES (?,?)",(k,v))

    def slot(self,t,p,side=None):
        self.db.execute("INSERT INTO grid(t,bid,ask) VALUES(?,?,?)",
                        (t,None if p is None else str(p-.01),None if p is None else str(p+.01)))
        for k,a in self.a.items():
            for e in a.step(t,p,side if k=="N.42" else None):
                self.db.execute("INSERT INTO events VALUES(?,?,?)",(e["t"],k,json.dumps(dict(key=k,**e))))
        self.set("checkpoint",json.dumps(dict(t=t,missed=3,accounts={k:a.to_dict() for k,a in self.a.items()})))
        self.db.commit()

    def trade(self,t,price):
        self.slot(t,100,1)
        self.slot(t+100,100)
        self.slot(t+200,price)
        self.slot(t+300,price)

    def test_matched_days_and_midnight_position(self):
        self.slot(500,100)
        self.slot(DAY,100)
        self.slot(2*DAY-200,100,1)
        self.slot(2*DAY-100,100)
        self.slot(2*DAY,101)
        self.slot(2*DAY+100,102)
        self.slot(3*DAY,100)
        self.trade(3*DAY+1000,97)
        self.slot(4*DAY,100)
        self.trade(4*DAY+1000,110) # partial day affects total but not Sharpe
        n,f=summarize(self.root)
        self.assertEqual(n["daily_n"],3)
        returns=[.01,102/101-1,-.03]
        self.assertAlmostEqual(n["annualized_sharpe"],math.sqrt(365)*statistics.mean(returns)/statistics.stdev(returns))
        self.assertAlmostEqual(n["gross_return"],1.02*.97*1.1-1)
        self.assertAlmostEqual(n["max_drawdown"],.03)
        self.assertEqual(n["turnover"],6)
        self.assertIsNone(f["annualized_sharpe"])
        self.assertIn("ZERO SD",f["flags"])

    def test_no_bridging_and_missing_current_mark(self):
        self.slot(500,100)
        self.slot(DAY,100)
        self.slot(2*DAY,None)
        self.slot(3*DAY,100)
        self.slot(4*DAY,100)
        self.slot(4*DAY+5000,100,-1)
        self.slot(4*DAY+5100,100)
        self.slot(4*DAY+5200,None)
        n,f=summarize(self.root)
        self.assertEqual(n["daily_n"],1)
        self.assertEqual(f["skipped_days"],2)
        self.assertIn("SMALL N",n["flags"])
        self.assertIsNone(n["equity"])
        self.assertEqual(f["equity"],10000)
        self.assertIsNone(n["gross_return"])

    def test_warmup_and_checkpoint_consistency(self):
        self.db.execute("DELETE FROM meta WHERE k='first_decision_utc'")
        self.slot(0,100)
        self.slot(DAY,100)
        self.assertEqual(summarize(self.root)[0]["daily_n"],0)
        self.db.execute("DELETE FROM grid WHERE t=?",(DAY,))
        self.db.commit()
        with self.assertRaises(ValueError):
            summarize(self.root)

    def test_read_only(self):
        with self.assertRaises(sqlite3.Error):
            summarize(self.root/"missing")
        self.assertFalse((self.root/"missing").exists())


if __name__=="__main__":
    unittest.main()
