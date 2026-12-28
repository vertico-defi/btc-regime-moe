import hashlib
import json
import os
import sqlite3
import sys
import unittest
import uuid
import zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from production_recovery_observer import _inspect, encode


class RecoveryObserverTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(__file__).resolve().parent / ('synthetic_recovery_' + uuid.uuid4().hex)
        self.base.mkdir(mode=0o700)
        self.folder = self.base / 'run'
        self.folder.mkdir(mode=0o700)
        sig = {'schema': 'five_production_v1', 'roster': ['VOL','NET','FIX','GATE','REG']}
        marker = self.base / 'generation.json'
        marker.write_text(json.dumps({'folder': 'run', 'signature_sha256': hashlib.sha256(encode(sig)).hexdigest()}))
        marker.chmod(0o600)
        path = self.folder / 'paper.sqlite3'
        db = sqlite3.connect(path)
        db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY, v BLOB); CREATE TABLE ticks(t INTEGER PRIMARY KEY); CREATE TABLE cohort_plans(id TEXT PRIMARY KEY,digest TEXT,payload BLOB); CREATE TABLE decisions(t INTEGER PRIMARY KEY); CREATE TABLE events(t INTEGER);')
        state = {'kind':'cohort_v1', 'timestamp_ms':100, 'missed':0, 'decisions':0, 'faulted':False, 'pending_cohorts':{}, 'cohort_index':{}, 'accounts':{}}
        db.execute('INSERT INTO meta VALUES (?,?)', ('signature', encode({'scope':'production', 'signature':sig})))
        db.execute('INSERT INTO meta VALUES (?,?)', ('checkpoint', zlib.compress(encode(state))))
        db.execute('INSERT INTO ticks VALUES (100)')
        db.commit(); db.close(); path.chmod(0o600)

    def test_existing_empty_standby(self):
        result = _inspect(self.base, self.folder)
        self.assertEqual(result['status'], 'standby_candidate')
        self.assertFalse(result['ownership_verified'])

    def test_tampered_generation_is_rejected(self):
        marker = self.base / 'generation.json'
        marker.write_text(json.dumps({'folder':'run', 'signature_sha256':'0'*64}))
        with self.assertRaises(ValueError):
            _inspect(self.base, self.folder)

    def test_corrupt_checkpoint_is_rejected(self):
        db = sqlite3.connect(self.folder / 'paper.sqlite3')
        db.execute('UPDATE meta SET v=? WHERE k=?', (b'bad', 'checkpoint'))
        db.commit(); db.close()
        with self.assertRaises(zlib.error):
            _inspect(self.base, self.folder)

    def test_empty_standby_with_orphan_plan_is_rejected(self):
        db = sqlite3.connect(self.folder / 'paper.sqlite3')
        db.execute('INSERT INTO cohort_plans VALUES (?,?,?)', ('five', '0'*64, b'{}'))
        db.commit(); db.close()
        with self.assertRaises(ValueError):
            _inspect(self.base, self.folder)

    def test_pending_cohort_requires_intact_plan(self):
        state = {'kind':'cohort_v1', 'timestamp_ms':100, 'missed':0, 'decisions':0, 'faulted':False, 'pending_cohorts':{'five':['VOL','NET','FIX','GATE','REG']}, 'cohort_index':{}, 'accounts':{}}
        plan = {'cohort_id':'five','roster':['VOL','NET','FIX','GATE','REG'], 'recipe_sha256':'1'*64, 'verification_sha256':'2'*64, 'initial_wealth':10000}
        raw = encode(plan)
        db = sqlite3.connect(self.folder / 'paper.sqlite3')
        db.execute('UPDATE meta SET v=? WHERE k=?', (zlib.compress(encode(state)), 'checkpoint'))
        db.execute('INSERT INTO cohort_plans VALUES (?,?,?)', ('five', hashlib.sha256(raw).hexdigest(), raw))
        db.commit(); db.close()
        self.assertEqual(_inspect(self.base, self.folder)['status'], 'successor_pending_recovery')
        db = sqlite3.connect(self.folder / 'paper.sqlite3')
        db.execute('UPDATE cohort_plans SET digest=?', ('0'*64,))
        db.commit(); db.close()
        with self.assertRaises(ValueError):
            _inspect(self.base, self.folder)


if __name__ == '__main__': unittest.main()
