"""Consume one scheduler ticket before invoking the sealed, separately guarded driver."""
from pathlib import Path
import hashlib
import json
import os
import time

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent / "eligibility24_20261231"
DIGEST = "d24b05c832ecce126622468fdd5e1b42800ce220c0c4ad6dc6f0b328d6db0574"
RECEIPT = "5bf00c756d2ed28df4d90cf9bff2ea9a38d3a3e2130beb0f879d226bcedb0207"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def dispatch():
    manifest = PLAN / "proposal.json"
    if digest(manifest) != DIGEST:
        raise ValueError("unapproved manifest")
    doc = json.loads(manifest.read_bytes())
    for name, expected in doc["sources"].items():
        if Path(name).name != name or digest(PLAN / name) != expected:
            raise ValueError("sealed source differs")
    approval = PLAN / "private/live-approval.json"
    if approval.is_symlink() or approval.stat().st_uid != os.getuid() or approval.stat().st_mode & 0o077 or digest(approval) != RECEIPT:
        raise ValueError("private receipt differs")
    now = time.time_ns()
    start = doc["public_start_ms"]
    if not start-85000 <= now//1000000 <= start-30000:
        raise ValueError("registered dispatch window closed or not open")
    target = HERE / "private/dispatch-once.json"
    with target.open("x") as out:
        json.dump({"plan": DIGEST, "invocation": os.environ["INVOCATION_ID"], "dispatch_ns": now}, out)
        out.flush()
        os.fsync(out.fileno())
    fd = os.open(target.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

if __name__ == "__main__":
    dispatch()
