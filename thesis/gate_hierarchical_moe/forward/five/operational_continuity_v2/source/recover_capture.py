"""Existing recovery timer hook for a rate-limited public recorder. No paper actions."""
from contextlib import closing
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
UNIT = "gate-five-capture.service"
HELPER = "gate-five-recovery.service"
UNITS = Path.home() / ".config/systemd/user"
STATE = ROOT.parent / "operations_20270101/state"
RECEIPTS = STATE / "capture-recovery"
NAME = "gate-five-capture-recovery-v2"
RUNTIME = ROOT.parents[2] / "experiments/macrohft_benchmark/.venv311/bin/python"
SAFE_EXITS = {"RuntimeError: capture headroom", "RuntimeError: capture health or storage limit"}


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def show(unit):
    fields = "Id,ActiveState,SubState,MainPID,InvocationID,UnitFileState,FragmentPath,DropInPaths,Job,NeedDaemonReload"
    out = subprocess.check_output(["systemctl", "--user", "show", unit, "-p", fields], text=True, timeout=5)
    return dict(row.split("=", 1) for row in out.splitlines())


def failed(state):
    return (state["Id"] == UNIT and state["ActiveState"] == state["SubState"] == "failed"
            and state["MainPID"] == "0" and not state["Job"] and state["UnitFileState"] == "enabled"
            and not state["DropInPaths"] and state["NeedDaemonReload"] == "no"
            and state["FragmentPath"] == str(UNITS / UNIT)
            and re.fullmatch(r"[a-f0-9]{32}", state["InvocationID"]) is not None)


def denial_for_health_exit(rows, invocation, now, unit=UNIT, cooldown=600_000_000):
    """Match the last real start, its single known exception and the manager's first denial."""
    boot = None
    latest_start = None
    exceptions = []
    denials = []
    previous = -1
    for row in rows:
        at = int(row["__MONOTONIC_TIMESTAMP"])
        this_boot = row.get("_BOOT_ID")
        if not this_boot or (boot and this_boot != boot) or at < previous:
            return None
        boot, previous = this_boot, at
        message = row["MESSAGE"]
        if row.get("_COMM") == "systemd" and row.get("USER_UNIT") == unit:
            key = row.get("USER_INVOCATION_ID")
            if message.startswith("Started " + unit):
                latest_start = (key, at)
            if key == invocation and message == unit + ": Start request repeated too quickly.":
                denials.append(at)
        if row.get("_SYSTEMD_USER_UNIT") == unit and row.get("_SYSTEMD_INVOCATION_ID") == invocation:
            if re.match(r"^[A-Za-z_][\w.]*?(?:Error|Exception):", message):
                exceptions.append((at, message))
    if not latest_start or latest_start[0] != invocation or len(exceptions) != 1 or not denials:
        return None
    at, message = exceptions[0]
    recognized = message in SAFE_EXITS or message in {"RuntimeError: capture guard " + label for label in (
        "memory_floor","memory_duration","memory_repeat","memory_pressure","io_pressure","sink_health","storage_floor","store_cap","swap")}
    if not recognized or not latest_start[1] <= at < min(denials) <= now - cooldown:
        return None
    return min(denials)


def authorized():
    receipt = ROOT / "capture-recovery.cred"
    doc = json.loads(subprocess.check_output(
        ["systemd-creds", "--user", "--name=" + NAME, "decrypt", str(receipt), "-"], timeout=5))
    require(doc["scope"] == "one normal public-recorder start per known health incident" and
            doc["uid"] == os.getuid() and time.time() <= doc["until"] and
            doc["helper"] == sha(Path(__file__)) and doc["unit"] == sha(UNITS / HELPER) and
            doc["release"] == sha(ROOT / "release.json"), "recorder recovery grant differs")
    config = json.loads((ROOT / "release.json").read_bytes())
    require(all(Path(p).resolve() == Path(p) and sha(Path(p)) == digest for p, digest in config["capture"].items())
            and (UNITS / UNIT).resolve() == UNITS / UNIT and sha(UNITS / UNIT) == sha(ROOT / UNIT),
            "capture binding differs")
    h = show(HELPER)
    require(not h["DropInPaths"] and h["NeedDaemonReload"] == "no" and h["FragmentPath"] == str(UNITS / HELPER)
            and (UNITS / HELPER).resolve() == UNITS / HELPER, "timer helper binding differs")


def budget(stamps, now):
    return all(0 <= now - x for x in stamps) and sum(now-x < 3600 for x in stamps) < 2 and sum(now-x < 86400 for x in stamps) < 4


def recover():
    state = show(UNIT)
    if not failed(state):
        return "recorder requires no bounded dispatch"
    inv = state["InvocationID"]
    authorized()
    log = subprocess.check_output(["journalctl", "--user", "-b", "-u", UNIT, "-o", "json", "--no-pager"],
                                  text=True, timeout=10)
    deny = denial_for_health_exit(map(json.loads, log.splitlines()), inv, time.monotonic_ns() // 1000)
    if deny is None:
        return "recorder held for cooldown or unmatched evidence"
    sys.path.insert(0, str(ROOT))
    from capture import resources, CAP, DB
    if not resources(STATE, CAP):
        return "recorder still outside resource allowance"
    RECEIPTS.mkdir(mode=0o700, exist_ok=True)
    require(RECEIPTS.resolve() == RECEIPTS and not RECEIPTS.stat().st_mode & 0o077, "unsafe receipt directory")
    attempt = RECEIPTS / inv
    if attempt.exists() or not budget([json.loads(f.read_bytes())["time"] for f in RECEIPTS.iterdir()], time.time()):
        return "recorder duplicate or rolling budget exhausted"
    with (STATE / "capture.lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(DB.resolve() == DB and DB.is_file() and not DB.stat().st_mode & 0o077, "unverified capture database")
        with closing(sqlite3.connect(DB.as_uri()+"?mode=ro", uri=True, timeout=1)) as db:
            db.execute("pragma query_only=ON")
            deadline = time.monotonic() + 30
            db.set_progress_handler(lambda: int(time.monotonic() > deadline), 50000)
            db.execute("begin")
            require(db.execute("pragma quick_check").fetchall() == [("ok",)], "capture journal integrity")
            t, ns = db.execute("select t,capture_ns from frame order by t desc limit 1").fetchone()
            require(t*1_000_000 <= ns < (t+100)*1_000_000 <= time.time_ns(), "invalid durable capture prefix")
        # Require healthy observations spanning six seconds before one normal start.
        for i in range(3):
            if not resources(STATE, CAP):
                return "recorder held during resource recheck"
            if i < 2:
                time.sleep(3)
        latest = show(UNIT)
        require(failed(latest) and latest["InvocationID"] == inv, "recorder incident changed")
        authorized()
        with attempt.open("xb") as f:
            f.write(json.dumps(dict(time=time.time(), denial_us=deny, last_slot=t)).encode())
            f.flush()
            os.fsync(f.fileno())
        fd = os.open(RECEIPTS, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    # Native rate limits and the recorder's exclusive writer lock remain binding.
    final = show(UNIT)
    require(failed(final) and final["InvocationID"] == inv, "recorder changed after reservation")
    subprocess.run(["systemctl", "--user", "--job-mode=fail", "start", UNIT], check=True, timeout=15)
    return "requested one ordinary recorder start"


if __name__ == "__main__":
    os.umask(0o077)
    require(Path(sys.executable) == RUNTIME and sys.flags.isolated and sys.dont_write_bytecode, "pinned interpreter required")
    print(recover(), flush=True)
