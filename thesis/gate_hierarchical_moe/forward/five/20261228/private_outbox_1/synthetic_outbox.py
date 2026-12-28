"""Durable bounded synthetic outbox; no production journal or network access.

Transport, journal adapter and the independently supplied contract are intentionally
absent.  This fixture is not a production exporter and cannot send observations.
"""
import hashlib
import os
import sqlite3
from pathlib import Path


class Outbox:
    def __init__(self, path, *, max_bytes):
        path = Path(path).absolute()
        if path.name != "synthetic_outbox.sqlite3" or "synthetic" not in path.parent.name:
            raise ValueError("synthetic fixture scope required")
        if path.parent.is_symlink() or path.parent.resolve() != path.parent or path.is_symlink():
            raise ValueError("unsafe fixture path")
        if type(max_bytes) is not int or max_bytes < 1:
            raise ValueError("invalid capacity")
        self.max_bytes = max_bytes
        self.db = sqlite3.connect(path, timeout=1, isolation_level=None)
        self.db.executescript("""PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL;
          CREATE TABLE IF NOT EXISTS batches(seq INTEGER PRIMARY KEY, digest TEXT NOT NULL, payload BLOB NOT NULL, ack INTEGER NOT NULL DEFAULT 0);
          CREATE TABLE IF NOT EXISTS gaps(seq INTEGER PRIMARY KEY, digest TEXT NOT NULL, reason TEXT NOT NULL);
          CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v INTEGER NOT NULL);
          INSERT OR IGNORE INTO meta VALUES('last_seen',0);
        """)

    def add(self, seq, payload):
        if type(seq) is not int or seq <= 0 or type(payload) is not bytes or not payload:
            raise ValueError("invalid synthetic batch")
        digest = hashlib.sha256(payload).hexdigest()
        self.db.execute("BEGIN IMMEDIATE")
        try:
            last = self.db.execute("SELECT v FROM meta WHERE k='last_seen'").fetchone()[0]
            if seq <= last:
                row = self.db.execute("SELECT digest FROM batches WHERE seq=? UNION ALL SELECT digest FROM gaps WHERE seq=?", (seq,seq)).fetchone()
                if row is None or row[0] != digest:
                    raise ValueError("conflicting or missing sequence")
                self.db.execute("COMMIT")
                return "duplicate"
            if seq != last + 1:
                raise ValueError("sequence discontinuity")
            used = self.db.execute("SELECT coalesce(sum(length(payload)),0) FROM batches").fetchone()[0]
            if used + len(payload) > self.max_bytes:
                self.db.execute("INSERT INTO gaps VALUES(?,?,?)", (seq,digest,"capacity"))
                result = "gap"
            else:
                self.db.execute("INSERT INTO batches(seq,digest,payload) VALUES(?,?,?)", (seq,digest,payload))
                result = "queued"
            self.db.execute("UPDATE meta SET v=? WHERE k='last_seen'", (seq,))
            self.db.execute("COMMIT")
            return result
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def pending(self):
        return self.db.execute("SELECT seq,digest,payload FROM batches WHERE ack=0 ORDER BY seq").fetchall()

    def acknowledge(self, seq, digest):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            row = self.db.execute("SELECT digest,ack FROM batches WHERE seq=?", (seq,)).fetchone()
            if row is None or row[0] != digest:
                raise ValueError("acknowledgement mismatch")
            self.db.execute("UPDATE batches SET ack=1 WHERE seq=?", (seq,))
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def close(self):
        self.db.close()
