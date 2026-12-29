"""Synthetic journal tests. FIVE_EXPERIMENT supplies the frozen accounting implementation."""
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import journal_dashboard as dashboard
from verify_frame import verify

ROOT = Path(os.environ["FIVE_EXPERIMENT"]).resolve()
sys.path.insert(0, str(ROOT / "src"))
from account import Account


def pack(value):
    return zlib.compress(json.dumps(value).encode())


class Dashboard(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE ticks(t INTEGER PRIMARY KEY,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size);
            CREATE TABLE meta(k TEXT PRIMARY KEY,v);
            CREATE TABLE decisions(t INTEGER PRIMARY KEY,payload);
            CREATE TABLE sessions(first_slot,ended_ms);
            INSERT INTO sessions VALUES(100, NULL);
            INSERT INTO ticks VALUES(100000,99900,99980,'1','100',1,'102',2);
        """)
        self.roster = list(dashboard.POLICIES)
        self.accounts = {k: Account() for k in self.roster}
        for policy, signal in [("NET", 1), ("FIX", -1)]:
            self.accounts[policy].step(100, "100", signal)
            self.accounts[policy].step(200, "100")
        self.accounts["VOL"].step(100, "100", -1)
        self.state = {"timestamp_ms": 100000, "missed": 11, "faulted": False,
                      "cohort_index": {"five": {"roster": self.roster, "t0": 100}},
                      "accounts": {json.dumps(["five", k], separators=(",", ":")): a.to_dict()
                                   for k, a in self.accounts.items()}}
        self.checkpoint()
        self.d = dict(timestamp_ms=60000, finished_ms=60004, on_time=True, risk_allowed=True,
                      features={"timestamp_ms": 60000, "X0": [0.0], "original": {"I": 0}},
                      state=[0.6, 0.4], heads=[[0.4]], economic_heads=[0.4],
                      predictions={k: dict(breakout=0.0, threshold=0.25, direction=0.5,
                                           call=0, reason="BREAKOUT") for k in self.roster})

    def checkpoint(self):
        self.db.execute("INSERT OR REPLACE INTO meta VALUES('checkpoint',?)", (pack(self.state),))

    def decision(self):
        self.db.execute("INSERT OR REPLACE INTO decisions VALUES(60000,?)", (pack(self.d),))

    def read(self, at=100080):
        return dashboard.read_frame(self.db, Account, lambda: at)

    def test_accounting_and_absent_inference(self):
        f = self.read()
        self.assertEqual(f["accounts"]["NET"]["unrealized"], 100)
        self.assertEqual(f["accounts"]["FIX"]["unrealized"], -100)
        self.assertEqual(f["accounts"]["VOL"]["pending"], "OPEN SHORT")
        self.assertIn("No committed inference batch", dashboard.render(f))
        verify(self.db, Account, 100080)
        with self.assertRaisesRegex(ValueError, "No committed inference"):
            dashboard.trace(f, "GATE")

    def test_time_sources_and_prior_session(self):
        self.decision()
        self.db.execute("INSERT INTO sessions VALUES(99000,100001)")
        f = self.read(900000)
        text = dashboard.render(f)
        self.assertIn("Earlier session", text)
        self.assertIn("800,100 ms", text)
        self.assertIn("840,000 ms", text)
        self.assertIn("0.000000", text)
        self.assertEqual(dashboard.trace(f, "REG")["features"], self.d["features"])
        verify(self.db, Account, 900000)

    def test_missing_book_and_marks(self):
        self.db.execute("UPDATE ticks SET bid=NULL,ask=NULL,exchange_ms=NULL,receive_ms=NULL")
        f = self.read()
        self.assertIsNone(f["accounts"]["FIX"]["equity"])
        self.assertEqual(f["accounts"]["REG"]["equity"], 10000)
        verify(self.db, Account, 100080)

    def test_committed_error_preserves_accounts(self):
        self.d = dict(timestamp_ms=60000, finished_ms=60010, risk_allowed=False, on_time=False,
                      error_type="ValueError", predictions={}, enrolled=[])
        self.decision()
        verify(self.db, Account, 100080)
        self.assertIn("Inference error", dashboard.render(self.read()))

    def test_inconsistent_rows_refused(self):
        self.d["features"]["timestamp_ms"] += 60000
        self.decision()
        with self.assertRaisesRegex(ValueError, "mismatched decision"):
            self.read()
        self.db.execute("DELETE FROM decisions")
        self.db.execute("UPDATE ticks SET ask='99'")
        with self.assertRaisesRegex(ValueError, "Invalid committed"):
            self.read()
        self.state["timestamp_ms"] -= 100
        self.checkpoint()
        with self.assertRaisesRegex(ValueError, "checkpoint differ"):
            self.read()

    def test_missing_policy_is_never_filled_from_another_batch(self):
        self.d["predictions"].pop("REG")
        self.decision()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.read()
        self.state["accounts"].pop('["five","NET"]')
        self.checkpoint()
        with self.assertRaisesRegex(ValueError, "five enrolled accounts"):
            self.read()

    def test_concurrent_commit_does_not_mix_frames(self):
        with tempfile.TemporaryDirectory() as folder:
            filename = Path(folder) / "fixture.sqlite3"
            self.db.commit()
            writer = sqlite3.connect(filename)
            reader = None
            try:
                self.db.backup(writer)
                writer.execute("PRAGMA journal_mode=WAL")
                reader = sqlite3.connect(filename.as_uri() + "?mode=ro", uri=True)
                reader.execute("PRAGMA query_only=ON")
                reader.execute("BEGIN")
                # Pin the snapshot before the writer publishes the next tick.
                reader.execute("SELECT max(t) FROM ticks").fetchone()
                with writer:
                    writer.execute("INSERT INTO ticks VALUES(100100,100010,100080,'2','100',1,'102',2)")
                    new_state = {**self.state, "timestamp_ms": 100100, "missed": 12}
                    writer.execute("UPDATE meta SET v=? WHERE k='checkpoint'", (pack(new_state),))
                old = dashboard.read_frame(reader, Account, lambda: 100200)
                self.assertEqual((old["slot_ms"], old["missed"]), (100000, 11))
                reader.rollback()
                reader.execute("BEGIN")
                new = dashboard.read_frame(reader, Account, lambda: 100210)
                self.assertEqual((new["slot_ms"], new["missed"]), (100100, 12))
                with self.assertRaises(sqlite3.OperationalError):
                    reader.execute("UPDATE meta SET v=NULL")
            finally:
                if reader is not None:
                    reader.close()
                writer.close()

    def test_verifier_detects_wrong_display_and_trace(self):
        self.decision()
        out = dashboard.render(self.read())
        with patch.object(dashboard, "render", return_value=out.replace("10,100.00", "10,000.00")):
            with self.assertRaisesRegex(ValueError, "NET accounting"):
                verify(self.db, Account, 100080)
        with patch.object(dashboard, "trace", return_value={}):
            with self.assertRaisesRegex(ValueError, "full trace"):
                verify(self.db, Account, 100080)


if __name__ == "__main__":
    unittest.main()
