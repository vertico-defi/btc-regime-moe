import hashlib
import sys
import unittest
import uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from synthetic_outbox import Outbox


class TestOutbox(unittest.TestCase):
    def test_restart_duplicate_ack_conflict_and_capacity(self):
        root = Path(__file__).resolve().parent / ("synthetic_" + uuid.uuid4().hex)
        root.mkdir(mode=0o700)
        path = root / "synthetic_outbox.sqlite3"
        box = Outbox(path, max_bytes=8)
        self.assertEqual(box.add(1, b"alpha"), "queued")
        self.assertEqual(box.add(2, b"beta"), "gap")
        with self.assertRaises(ValueError): box.add(4, b"oops")
        box.close()
        box = Outbox(path, max_bytes=8)
        self.assertEqual(box.add(1, b"alpha"), "duplicate")
        self.assertEqual(box.add(2, b"beta"), "duplicate")
        with self.assertRaises(ValueError): box.add(1, b"other")
        with self.assertRaises(ValueError): box.acknowledge(1, "bad")
        self.assertEqual(box.pending(), [(1, hashlib.sha256(b"alpha").hexdigest(), b"alpha")])
        box.acknowledge(1, hashlib.sha256(b"alpha").hexdigest())
        self.assertEqual(box.add(3, b"gamma"), "gap")
        box.close()
        box = Outbox(path, max_bytes=8)
        self.assertEqual(box.pending(), [])
        self.assertEqual(box.db.execute("SELECT seq,reason FROM gaps ORDER BY seq").fetchall(), [(2, "capacity"), (3, "capacity")])
        box.close()

    def test_refuses_nonfixture_path(self):
        with self.assertRaises(ValueError): Outbox("/tmp/production.sqlite3", max_bytes=8)


if __name__ == "__main__": unittest.main()
