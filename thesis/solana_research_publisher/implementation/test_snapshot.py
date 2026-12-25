import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from snapshot import read_snapshot

class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name)/'paper.sqlite3'
        self.db = sqlite3.connect(self.path)
        self.db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT); CREATE TABLE grid(t INTEGER PRIMARY KEY,bid TEXT,ask TEXT); CREATE TABLE minutes(t INTEGER PRIMARY KEY,data TEXT);')
        sig = dict(schema=1, mode='PAPER', fees=0, start=10000., arms=['N'], seeds=[42])
        account = dict(start=10000., cash=10100., position=1, qty=2., entry=100., halted=False, last_ms=1000, max_drawdown=.1, trades=2, turnover=5)
        cp = dict(t=1000, missed=0, accounts={'N.42':account})
        self.db.executemany('INSERT INTO meta VALUES (?,?)', [('signature',json.dumps(sig)),('checkpoint',json.dumps(cp)),('started_utc','2026-01-01T00:00:00+00:00')])
        self.db.execute('INSERT INTO grid VALUES (1000,?,?)',('109','111'))
        self.db.execute('INSERT INTO minutes VALUES (?,?)',(900,json.dumps({'finished_ms':950})))
        self.db.commit()
    def tearDown(self):
        self.db.close(); self.tmp.cleanup()
    def test_account_and_stale(self):
        row=read_snapshot(self.path,now_ms=2000,stale_ms=100)['portfolios'][0]
        self.assertEqual(row['equity'],10120)
        self.assertEqual(row['realized_pnl'],100)
        self.assertEqual(row['unrealized_pnl'],20)
        self.assertEqual(row['status'],'stale')
    def test_missing_mark_is_unavailable(self):
        self.db.execute('UPDATE grid SET bid=NULL,ask=NULL'); self.db.commit()
        row=read_snapshot(self.path,now_ms=1000)['portfolios'][0]
        self.assertIsNone(row['equity']); self.assertIsNone(row['unrealized_pnl']); self.assertEqual(row['status'],'unavailable')
    def test_mismatch_fails_closed(self):
        self.db.execute('INSERT INTO grid VALUES (2000,?,?)',('109','111')); self.db.commit()
        with self.assertRaisesRegex(ValueError,'checkpoint/grid mismatch'): read_snapshot(self.path,now_ms=2000)

if __name__ == '__main__': unittest.main()
