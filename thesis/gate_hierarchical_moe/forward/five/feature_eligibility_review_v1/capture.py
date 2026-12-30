"""One bounded SQLite online backup of the enrolled, advancing paper journal."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import time
import zlib


def capture(folder, target, reserve):
    if folder.resolve() != folder or target.resolve() != target or target.exists():
        raise ValueError("use canonical paths and a new private destination")
    if target.is_relative_to(folder.parent) or target.parent.stat().st_mode & 0o077:
        raise ValueError("use a private directory outside the production tree")
    if reserve < 20 * 1024**3:
        raise ValueError("pass the current protected reserve and operating allowance")
    src = folder / "paper.sqlite3"
    marker = json.loads((folder.parent / "generation.json").read_text())
    if marker["folder"] != folder.name or not all((folder / (src.name + suffix)).is_file() for suffix in ("-wal", "-shm")):
        raise ValueError("active production generation required")
    if shutil.disk_usage(target.parent).free < reserve + 2 * src.stat().st_size:
        raise ValueError("insufficient space above operating margin")
    os.umask(0o077)
    with closing(sqlite3.connect(src.as_uri() + "?mode=ro", uri=True, timeout=.5)) as source:
        source.execute("pragma query_only=ON")
        source.execute("begin")
        start = time.monotonic()
        signature = json.loads(source.execute("select v from meta where k='signature'").fetchone()[0])
        inner = signature["signature"]
        digest = hashlib.sha256(json.dumps(inner, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        assert signature["scope"] == "production" and inner["schema"] == "five_production_v1"
        assert digest == marker["signature_sha256"]
        cutoff = source.execute("select max(t) from ticks").fetchone()[0]
        assert 0 <= time.time()*1000-cutoff < 3000
        def bounded(status, remaining, total):
            if time.monotonic()-start > 2.5:
                raise TimeoutError("release the live reader")
        target.touch(mode=0o600, exist_ok=False)
        with closing(sqlite3.connect(target)) as dst:
            source.backup(dst, pages=128, progress=bounded, sleep=.01)
    elapsed = time.monotonic()-start
    # Export validation is performed entirely off the live database.
    with closing(sqlite3.connect(target.as_uri()+"?mode=ro&immutable=1", uri=True)) as db:
        assert db.execute("pragma integrity_check").fetchall() == [("ok",)]
        cp = json.loads(zlib.decompress(db.execute("select v from meta where k='checkpoint'").fetchone()[0]))
        assert cp["timestamp_ms"] == cutoff == db.execute("select max(t) from ticks").fetchone()[0]
        assert cp["cohort_index"]["five"]["roster"] == ["VOL","NET","FIX","GATE","REG"]
    target.chmod(0o400)
    with target.open("rb") as stream:
        snapshot_digest=hashlib.file_digest(stream,"sha256").hexdigest()
    print(json.dumps(dict(cutoff=cutoff, enrollment=cp["cohort_index"]["five"]["t0"],
                          snapshot_sha256=snapshot_digest,
                          live_read_seconds=elapsed, bytes=target.stat().st_size)))


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("target", type=Path)
    p.add_argument("reserve", type=int)
    args=p.parse_args()
    capture(args.folder.absolute(),args.target.absolute(),args.reserve)
