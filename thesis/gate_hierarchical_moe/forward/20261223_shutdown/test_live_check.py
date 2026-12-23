"""Synthetic account fixtures only. No private inputs, quotes or network."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from experts import Experts
from frozen import P3A, P3B
from monitor import Journal, fingerprint
from stream import Engine, Tape
from verify_live import ARMS, SEEDS, START, audit, heartbeat

T0 = 3600000


def layer(d, widths, bias):
    return [(np.arange(d*widths, dtype=float).reshape(widths, d)*.0001, np.array(bias))]


class Synthetic:
    arms = ARMS
    seeds = SEEDS
    ids = {"fixture": True}

    def __init__(self):
        self.head = {seed: (np.zeros(3), np.ones(3)) for seed in SEEDS}
        e = self.models = object.__new__(Experts)
        e.arms = ARMS
        e._mean, e._scale = np.zeros(9), np.ones(9)
        e._constant = np.zeros(9, dtype=bool)
        e._models = {}
        for seed in SEEDS:
            bank = [layer(9, 1, [b]) for b in (-1., .2, .5, 1.)]
            affine = layer(5, 4, [10., 0., 0., 0.])
            neural = layer(5, 2, [-.1, .2]) + layer(2, 4, [0., 0., 0., 10.])
            e._models[seed] = (bank, layer(9, 1, [0.]), {"F": None, "A": affine, "N": neural},
                               {"Nj": (bank, neural), "Aj": (bank, affine)})

    def predict(self, f, seed):
        h = [f["log_v"], abs(f["T"]), abs(f["Z"]), f["I"], f["D"]]
        pred = self.models.predict([f[k] for k in ("T","Z","J","R")], h, seed)
        return self.b, .15, h, pred


def book(t):
    x = 10000 + (t // 60000) ** 2
    return dict(t=t-160, recv=t-50, id=t, bid=str(x-1), ask=str(x+1), mid=str(x))


class LiveTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.m = Synthetic()
        self.j = Journal(self.folder, fingerprint(self.m, "PAPER", START))
        self.addCleanup(self.j.close)
        self.db = self.j.db
        parity = [dict(run=r, seed=s, rows=100, arms=a, max_abs_b=0, max_abs_p=0)
                  for r, a in [(P3A, ARMS[:4]), (P3B, ARMS[4:])] for s in SEEDS]
        (self.folder/"parity.json").write_text(json.dumps(parity))

    def build(self, breakout=.25, missing=False):
        self.m.b = breakout
        eng, tape = Engine(self.m), Tape()
        # Insert a synthetic historical grid and let the production engine
        # construct its minute endpoints and the real signal/event payloads.
        eng.accounts, accounts = {}, eng.accounts
        for t in range(T0-1800000, T0, 100):
            row = book(t)
            eng.tick(t, row)
            self.db.execute("INSERT INTO grid VALUES(?,?,?,?,?,?)",
                            (t,row["t"],row["recv"],row["id"],row["bid"],row["ask"]))
        eng.accounts = accounts
        for t in [T0, T0+100]:
            act, ev = eng.tick(t, None if missing and t > T0 else book(t), wall=lambda:t+7)
            self.j.record(eng, tape, act, ev, force=True)

    def verify(self):
        with patch("verify_live.breakout", return_value=(self.m.b, .15)):
            return audit(self.folder, self.m)

    def test_matched_entries_and_heartbeat(self):
        self.build()
        with patch("verify_live.time.time_ns", return_value=(T0+120)*1000000):
            self.assertEqual(heartbeat(self.folder)["stage"], "ready")
        self.assertEqual(self.verify()["accounts"], 18)
        self.assertGreater(self.db.execute("SELECT COUNT(*) FROM events").fetchone()[0], 0)
        self.db.execute("DELETE FROM events WHERE t=?", (T0,))
        self.db.commit()
        with self.assertRaisesRegex(ValueError, "settlement"):
            self.verify()

    def test_all_abstain_and_mass_rejection(self):
        self.build(.1)
        self.assertEqual(self.verify()["status"], "verified")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM events").fetchone()[0], 0)
        entry = json.loads(self.db.execute("SELECT data FROM minutes").fetchone()[0])
        entry["forecasts"]["A.43"]["up"] += .001
        self.db.execute("UPDATE minutes SET data=?", (json.dumps(entry),))
        self.db.commit()
        with self.assertRaisesRegex(ValueError, "forecast mismatch"):
            self.verify()

    def test_interrupted_entry_and_late_receipt(self):
        self.build(missing=True)
        self.assertTrue(self.verify()["accounting"])
        self.db.execute("UPDATE grid SET receive_ms=t+1 WHERE t=?", (T0-12300,))
        self.db.commit()
        with self.assertRaisesRegex(ValueError, "future book"):
            self.verify()

    def test_missing_slot(self):
        self.build()
        self.db.execute("DELETE FROM grid WHERE t=?", (T0-1000,))
        self.db.commit()
        with self.assertRaisesRegex(ValueError, "missing"):
            self.verify()

    def test_no_paper_state(self):
        self.assertEqual(heartbeat(self.folder)["status"], "pending")


if __name__ == "__main__":
    unittest.main()
