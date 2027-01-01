"""Resume an enrolled journal after a clean guard drain and expired systemd cooldown."""
import ast
from contextlib import closing
import json
from dataclasses import dataclass
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "host"))
import cutover as c

GUARD_PREFIX = "RuntimeError: supervisor requested a guarded drain: "
RESOURCE = {"swap_activity", "memory_pressure", "io_pressure", "memory_headroom", "disk_headroom"}
HEARTBEAT = {"paper_process_unconfirmed", "missing_or_stale_panel_stat", "successor_heartbeat_unconfirmed"}


def eligible(state):
    return (state["Id"] == c.UNIT and state["ActiveState"] == "failed"
            and state["SubState"] == "failed" and state["MainPID"] == "0"
            and state["UnitFileState"] == "enabled" and state["LoadState"] == "loaded"
            and state["Restart"] == "on-failure" and state["NeedDaemonReload"] == "no"
            and not state["Job"] and not state["DropInPaths"]
            and re.fullmatch(r"[a-f0-9]{32}", state["InvocationID"]) is not None)


@dataclass(frozen=True)
class Assessment:
    reason: str
    checkpoint: int | None = None
    remaining_us: int = 0


def assess_incident(rows, invocation, now_us):
    """Match the worker's clean checkpoint, guard exit and manager denial in one invocation."""
    checkpoint = None
    clean_at = guard_at = denied_at = None
    for row in rows:
        msg = row.get("MESSAGE", "")
        stamp = int(row["__MONOTONIC_TIMESTAMP"])
        if (row.get("_COMM") == "systemd" and row.get("USER_UNIT") == c.UNIT
                and row.get("USER_INVOCATION_ID") == invocation
                and msg == c.UNIT + ": Start request repeated too quickly."):
            denied_at = stamp
        if row.get("_SYSTEMD_USER_UNIT") != c.UNIT or row.get("_SYSTEMD_INVOCATION_ID") != invocation:
            continue
        if msg.startswith("{"):
            data = json.loads(msg)
            if data.get("status") == "active_paper_clean_drain":
                checkpoint = data["last_timestamp_ms"]
                clean_at = stamp
        if msg.startswith(GUARD_PREFIX):
            alerts = ast.literal_eval(msg[len(GUARD_PREFIX):])
            if isinstance(alerts, list) and alerts and (set(alerts) <= RESOURCE or set(alerts) == HEARTBEAT):
                guard_at = stamp
    if (type(checkpoint) is int and clean_at is not None and guard_at is not None
            and denied_at is not None and clean_at <= guard_at < denied_at <= now_us):
        remaining = max(0, denied_at + 3600 * 1000000 - now_us)
        if remaining:
            return Assessment("cooldown", remaining_us=remaining)
        return Assessment("eligible", checkpoint)
    return Assessment("incident evidence unmatched")


def clean_limited_incident(rows, invocation, now_us):
    return assess_incident(rows, invocation, now_us).checkpoint


def report(invocation, reason):
    print(f"Five recovery [{invocation}] {reason}", flush=True)


def read_log():
    result = subprocess.run(["/usr/bin/journalctl", "--user", "-b", "-u", c.UNIT,
                              "--output=json", "--no-pager"],
                            check=True, capture_output=True, text=True, timeout=10)
    return [json.loads(line) for line in result.stdout.splitlines()]


def journal(path):
    return sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=2)


def validate_recovery(grant, ready, checkpoint):
    from five_pilot_plan import evaluate
    from stopped_standby import _lock_owners
    grant.allow("open_recovery")
    host = c.Production(ready, grant)
    host.units = c.Units(c.NAMES, grant.plan["units"], grant.allow)
    with closing(journal(c.STATE / "transition.sqlite3")) as db:
        log = {k: json.loads(v) for k, v in db.execute("select label,data from log")}
    c.require(log["plan"] == grant.fingerprint and log["launch"] and log["final"]
              and "rolled_back" not in log, "transition binding changed")
    host.public_final = log["public_final"]
    host.frozen()
    host.units.inactive("paper")
    c.require(host.phase() == "successor_active_recovery", "only an enrolled cohort can resume")
    locks = [c.FOLDER / "writer.lock", c.FOLDER.parent / "single_writer.lock",
             c.STATE / "child.lock", c.STATE / "controller.lock", c.LEGACY / "paper_state/writer.lock"]
    c.require(not _lock_owners(locks), "existing owner")
    with closing(journal(c.FOLDER / "paper.sqlite3")) as db:
        db.execute("begin")
        c.require(db.execute("pragma quick_check").fetchall() == [("ok",)], "journal integrity")
        last = db.execute("select final_checkpoint,clean from sessions order by rowid desc limit 1").fetchone()
        state = json.loads(zlib.decompress(db.execute("select v from meta where k='checkpoint'").fetchone()[0]))
        c.require(last == (checkpoint, 1) and state["timestamp_ms"] == checkpoint and not state["faulted"],
                  "checkpoint differs from clean drain")
        validate_cohort(db, state)
    budget = evaluate()
    c.require(budget["status"] == "pilot_preflight_pass_pending_independent_review"
              and budget["free_bytes"] >= budget["required_free_bytes"], "source or capacity check")


def validate_cohort(db, state):
    roster = ["VOL", "NET", "FIX", "GATE", "REG"]
    expected_accounts = {json.dumps(["five", key], separators=(",", ":")) for key in roster}
    plans = db.execute("SELECT id,digest,payload FROM cohort_plans").fetchall()
    c.require(len(plans) == 1 and plans[0][0] == "five", "expected the enrolled cohort")
    _, digest, encoded = plans[0]
    plan = json.loads(encoded)
    c.require(c.digest(plan) == digest and plan["cohort_id"] == "five" and plan["initial_wealth"] == 10000
              and plan["roster"] == roster and set(state["accounts"]) == expected_accounts
              and set(state["cohort_index"]) == {"five"}, "cohort identity differs")
    cohort = state["cohort_index"]["five"]
    c.require(cohort["roster"] == roster and type(cohort["t0"]) is int and cohort["t0"] <= state["timestamp_ms"],
              "cohort enrollment differs")
    row = db.execute("SELECT payload FROM decisions WHERE t=?", (cohort["t0"],)).fetchone()
    c.require(row is not None, "enrollment decision missing")
    decision = json.loads(zlib.decompress(row[0]))
    c.require(decision["timestamp_ms"] == cohort["t0"] and decision["enrolled"] == ["five"]
              and set(decision["predictions"]) == set(roster), "enrollment decision differs")



def run():
    state = c.show(c.UNIT)
    if not eligible(state):
        if state.get("ActiveState") == "failed":
            report(state.get("InvocationID", "unknown"), "failed unit does not meet eligibility checks")
        return
    invocation = state["InvocationID"]
    sys.path.insert(0,str(HERE))
    from chain import classify
    import io
    import receiver
    maintenance=HERE.parent/'operations_20270101_v3'
    doc=json.loads((maintenance/'release.json').read_bytes())
    # No changed classifier may authorize itself. Check the installed encrypted
    # operating grant and the exact recovery/chain identities before dispatch.
    active=c.Grant(c.AUTH)
    from lifecycle_readiness import Readiness
    ready=Readiness()
    active.allow("open_recovery")
    c.require(active.amendment['release_sha256']==c.sha(maintenance/'release.json') and
              doc['recovery']==c.sha(Path(__file__)) and doc['chain']==c.sha(HERE/'chain.py'),'recovery code differs')
    now=time.monotonic_ns()//1000
    evidence=classify(read_log(),invocation,now)
    if not evidence:
        report(invocation,"incident evidence unmatched");return
    if now-evidence['denial']<120_000_000:
        report(invocation,"two-minute cooldown");return
    checkpoint=evidence['checkpoint']
    diagnostics=HERE.parent/'diagnostics_deployment_20261231T102656Z/receipts/guard-diagnostics.jsonl'
    index=receiver.Evidence(io.BytesIO(diagnostics.read_bytes()))
    c.require(not index.conflict_keys(),'conflicting diagnostic receiver evidence')
    records=[r for r in index.uncontested().values() if r['invocation']==evidence['origin']]
    with closing(journal(c.FOLDER/'paper.sqlite3')) as db:
        sid=db.execute('select id from sessions order by rowid desc limit 1').fetchone()[0]
    clean=[r for r in records if r['actor']=='worker' and r['action']=='clean' and r['session']==sid and r['checkpoint']==checkpoint]
    c.require(len(clean)==1 and any(r['actor']=='parent' and r['action']=='drain' and r['pid']==clean[0]['pid'] and
              r['start_ticks']==clean[0]['start_ticks'] and set(r['predicate'])==set(evidence['alerts']) for r in records),'receiver did not independently verify incident')
    reservations=HERE.parent/'operations_20270101/recovery-attempts'
    reservations.mkdir(mode=0o700,exist_ok=True)
    by_checkpoint=reservations/str(checkpoint)
    def within_budget():
        stamps=[json.loads(path.read_bytes())['time'] for path in reservations.iterdir()]
        return not by_checkpoint.exists() and sum(time.time()-x<3600 for x in stamps)<2 and sum(time.time()-x<86400 for x in stamps)<4
    if not within_budget():
        report(invocation,"bounded recovery budget exhausted or checkpoint already reserved");return
    from lifecycle_readiness import Readiness
    grant = active
    fragment = Path.home() / ".config/systemd/user" / c.UNIT
    c.require(state["FragmentPath"] == str(fragment) and fragment.resolve() == fragment
              and c.sha(fragment) == grant.plan["supervisor_sha256"], "unexpected unit")
    receipts = HERE / "attempts"
    receipts.mkdir(mode=0o700, exist_ok=True)
    receipt = receipts / invocation
    if receipt.exists():
        report(invocation, "dispatch already reserved; inspect receipt and manager history")
        return
    validate_recovery(grant, ready, checkpoint)
    # The previously retired original has no process or advancing panel. The existing
    # host checks independently establish its retirement. Every resource alert stays binding.
    report(invocation, "checking 120 seconds of quiet guards")
    for i in range(25):
        sample = ready.probe.read()
        if (sample["service_state"] != "inactive" or sample["monitor_count"] != 0
                or sample["warnings"] or set(sample["alerts"]) - {"paper_process_unconfirmed", "missing_or_stale_panel_stat"}):
            report(invocation, "deferred during quiet window " + json.dumps({
                "service_state": sample["service_state"], "monitor_count": sample["monitor_count"],
                "alerts": sample["alerts"], "warnings": sample["warnings"]}, sort_keys=True))
            return
        if i < 24:
            time.sleep(5)
    validate_recovery(grant, ready, checkpoint)
    current = c.show(c.UNIT)
    if not eligible(current) or current["InvocationID"] != invocation:
        report(invocation, "unit changed during observation")
        return
    c.require(c.sha(fragment) == grant.plan["supervisor_sha256"], "unit changed during observation")
    from chain import dispatch
    dispatch(c,eligible,within_budget,by_checkpoint,receipt,invocation,checkpoint,grant.fingerprint)
    report(invocation, "requested normal start of enrolled cohort")


if __name__ == "__main__":
    os.umask(0o077)
    c.require(sys.flags.isolated and sys.flags.dont_write_bytecode and Path(sys.executable) == c.PY,
              "pinned isolated interpreter required")
    run()
