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



def repeat_failure(rows,inv,now):
    """Recognize only a monotonic additional swap delta before accounting commit."""
    starts=[];denials=[];logs={};boots=set();last=0
    prefix='RuntimeError: clean admission drain '
    for row in rows:
        at=int(row["__MONOTONIC_TIMESTAMP"]);boot=row.get('_BOOT_ID')
        if at<last or at>now or not boot:return
        boots.add(boot);last=at
        msg=row.get('MESSAGE','')
        if row.get('_COMM')=='systemd' and row.get('USER_UNIT')==c.UNIT:
            key=row.get('USER_INVOCATION_ID')
            if key and msg.startswith('Started '+c.UNIT):starts.append((at,key))
            if key==inv and msg==c.UNIT+': Start request repeated too quickly.':denials.append(at)
        if row.get('_SYSTEMD_USER_UNIT')==c.UNIT:
            logs.setdefault(row.get('_SYSTEMD_INVOCATION_ID'),[]).append((at,row.get('_PID'),row.get('_UID'),msg))
    if len(boots)!=1 or not starts or starts[-1][1]!=inv or not denials:return
    end=min(denials)
    for begin,origin in reversed(starts[-3:]):
        msgs=logs.get(origin,[])
        if not msgs or not all(begin<=m[0]<end and m[2]==str(os.getuid()) for m in msgs):return
        exceptions=[m for m in msgs if re.match(r'^\w*(Error|Exception):',m[3])]
        if len(exceptions)==2:
            worker,parent=exceptions
            if (worker[0]<=parent[0] and parent[3]=='RuntimeError: successor exited with a failure'
                    and worker[3].startswith(prefix) and worker[1]!=parent[1]):break
            return
        # The predecessor classifier already admits this narrow pre-launch scan
        # failure. Prove a single parent process and reject any worker/JSON record.
        if (len(exceptions)!=1 or not re.fullmatch(r"PermissionError: \[Errno 13\] Permission denied: '/proc/[1-9][0-9]*/cwd'",exceptions[0][3])
                or len({m[1] for m in msgs})!=1 or any(m[3].startswith('{') for m in msgs)
                or not all(any(token in m[3] for m in msgs) for token in ('matching_writers(PUBLISHER','self.frozen()'))):return
        end=begin
    else:return
    try:
        f=json.loads(worker[3][len(prefix):]);pid,ticks,sid=f['worker'];before,after=f['change']
        if not (str(pid)==worker[1] and type(pid) is int and type(ticks) is int and ticks>0
                and re.fullmatch('[a-f0-9]{32}',sid) and f['stage'] in ('pre_step','pre_commit')
                and f['predicate']=='additional worker swap event' and f['error']=='RuntimeError'
                and type(f['monotonic_ns']) is int and begin<=f['monotonic_ns']//1000<=worker[0]
                and type(f['slot']) is int and f['slot']>0 and f['slot']%100==0
                and f['event'][1]==before and len(f['event'][0])==2 and f['event'][0]!=before
                and all(type(n) is int and 0<=n<=b for n,b in zip(f['event'][0],before))
                and len(before)==len(after)==2 and all(type(n) is int and n>=0 for n in before+after)
                and all(a>=b for b,a in zip(before,after)) and before!=after):return
    except (ValueError,TypeError,KeyError,IndexError):return
    return dict(origin=origin,denial=min(denials),repeat=f,boot=next(iter(boots)))

def corroborate(evidence,records,sid):
    clean=[r for r in records if r['actor']=='worker' and r['action']=='clean' and r['session']==sid]
    c.require(len(clean)==1,'missing or ambiguous clean witness')
    w=clean[0]
    if 'repeat' in evidence:
        f=evidence['repeat']
        c.require([w['pid'],w['start_ticks'],sid]==f['worker'] and w['boot']==evidence['boot'] and
                  not any(r.get('phase')=='ownership' or r.get('action')=='failed' for r in records) and
                  any(r['actor']=='worker' and r.get('phase')=='admission' and r['action']=='entries_prohibited'
                      and r['predicate']==['additional_swap_event'] and r['session']==sid and r['pid']==w['pid']
                      and r['start_ticks']==w['start_ticks'] and r['checkpoint']==w['checkpoint']
                      and r.get('first_failure')==f and 0<f['slot']<=w['checkpoint']
                      and r['boot']==w['boot'] and r['mono_ns']==f['monotonic_ns']<=w['mono_ns']
                      and [r['previous_pages'],r['current_pages']]==f['change'] for r in records),'uncorroborated resource event')
    else:
        c.require(w['checkpoint']==evidence['checkpoint'] and any(r['actor']=='parent' and r['action']=='drain' and
            r['pid']==w['pid'] and r['start_ticks']==w['start_ticks'] and set(r['predicate'])==set(evidence['alerts'])
            for r in records),'uncorroborated supervisor drain')
    return w['checkpoint']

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
    maintenance=HERE.parent/'operations_20270102_integrated'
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
    rows=read_log()
    evidence=classify(rows,invocation,now) or repeat_failure(rows,invocation,now)
    if not evidence:
        report(invocation,"incident evidence unmatched");return
    if now-evidence['denial']<120_000_000:
        report(invocation,"two-minute cooldown");return
    diagnostics=HERE.parent/'diagnostics_deployment_20261231T102656Z/receipts/guard-diagnostics.jsonl'
    index=receiver.Evidence(io.BytesIO(diagnostics.read_bytes()))
    c.require(not index.conflict_keys(),'conflicting diagnostic receiver evidence')
    records=[r for r in index.uncontested().values() if r['invocation']==evidence['origin']]
    with closing(journal(c.FOLDER/'paper.sqlite3')) as db:
        sid=db.execute('select id from sessions order by rowid desc limit 1').fetchone()[0]
    checkpoint=corroborate(evidence,records,sid)
    with closing(journal(c.FOLDER/'paper.sqlite3')) as db:
        cp=json.loads(zlib.decompress(db.execute("select v from meta where k='checkpoint'").fetchone()[0]))
        c.require(cp['timestamp_ms']==checkpoint and not cp['faulted'] and not cp['pending_cohorts'] and
                  all(not a['position'] and not a['pending_reason'] and not a['pending_side'] and not a['halted']
                      and a['gap_ms'] is None for a in cp['accounts'].values()),'unsafe accounting boundary')

    reservations=HERE.parent/'operations_20270101/recovery-attempts'
    if (reservations/str(checkpoint)).exists() or (HERE/'attempts'/invocation).exists():
        report(invocation,'prior checkpoint or invocation reservation; inspect original receipt');return
    c.require(c.sha(maintenance/'recover_capture.py')==doc['helper'],'progressive dispatch binding')
    import importlib.util
    from contextlib import contextmanager, ExitStack
    import fcntl
    spec=importlib.util.spec_from_file_location('bound_progressive_recovery',maintenance/'recover_capture.py')
    rate=importlib.util.module_from_spec(spec);spec.loader.exec_module(rate)
    grant = active
    fragment = Path.home() / ".config/systemd/user" / c.UNIT
    c.require(state["FragmentPath"] == str(fragment) and fragment.resolve() == fragment
              and c.sha(fragment) == grant.plan["supervisor_sha256"], "unexpected unit")
    def same():
        state=c.show(c.UNIT)
        c.require(eligible(state) and state['InvocationID']==invocation,'paper incarnation changed')
        grant.allow('open_recovery')
        c.require(c.sha(fragment)==grant.plan['supervisor_sha256'] and
                  grant.amendment['release_sha256']==c.sha(maintenance/'release.json') and
                  c.sha(Path(__file__))==doc['recovery'] and c.sha(maintenance/'recover_capture.py')==doc['helper']
                  and c.sha(HERE/'chain.py')==doc['chain'],'native unit or active recovery grant changed')
    @contextmanager
    def quiet():
        validate_recovery(grant,ready,checkpoint)
        for i in range(25):
            sample=ready.probe.read()
            if (sample['service_state']!='inactive' or sample['monitor_count']!=0 or sample['warnings']
                    or set(sample['alerts'])-{'paper_process_unconfirmed','missing_or_stale_panel_stat'}):
                raise rate.ResourcesNotReady('paper resource recheck held')
            if i<24:time.sleep(5)
        validate_recovery(grant,ready,checkpoint)
        # Native rate limiting stays effective. Leave time for the manager's own quota.
        stamps=[int(r['__MONOTONIC_TIMESTAMP'])/1e6 for r in read_log() if r.get('_COMM')=='systemd' and
                r.get('USER_UNIT')==c.UNIT and r['MESSAGE'].startswith('Started '+c.UNIT)]
        if len(stamps)>=3 and time.monotonic()<stamps[-3]+3602:
            raise rate.ResourcesNotReady('native start allowance held')
        from continuity import Captures
        source=Captures()
        try:
            source.owner()
            t,book=source.db.execute('select t,quote from frame order by t desc limit 1').fetchone()
            fresh=json.loads(book) if book else None
            if not (fresh and fresh['exchange_ms']<=fresh['receive_ms']<=t<=time.time_ns()//1000000
                    and time.time_ns()//1000000-fresh['exchange_ms']<=2000):
                raise rate.ResourcesNotReady('waiting for genuine fresh capture')
        finally:source.db.close()
        with ExitStack() as leases:
            for path in (c.STATE/'controller.lock',c.STATE/'child.lock',c.FOLDER.parent/'single_writer.lock',
                         c.FOLDER/'writer.lock',c.LEGACY/'paper_state/writer.lock'):
                leases.enter_context(c.locked(path))
            same()
            yield
    store=reservations.parent/'paper-integrated-recovery'
    store.mkdir(mode=0o700,exist_ok=True);rate.private(store,True)
    with (store/'dispatch.lock').open('a') as lock:
        rate.private(store/'dispatch.lock');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        dbpath=store/'attempts.sqlite3'
        if os.path.lexists(dbpath):rate.private(dbpath)
        with closing(sqlite3.connect(dbpath,isolation_level=None,timeout=1)) as db:
            rate.ledger(db)
            history=[json.loads(path.read_bytes())['time'] for path in reservations.iterdir()]
            try:
                status,wait=rate.dispatch(db,invocation,lambda:time.monotonic()-evidence['denial']/1e6,
                       history,quiet,same,lambda:c.ctl('--job-mode=fail','start',c.UNIT))
                report(invocation,status+' recheck_seconds='+str(round(wait,2)))
            except rate.ResourcesNotReady as err:report(invocation,str(err))


if __name__ == "__main__":
    os.umask(0o077)
    c.require(sys.flags.isolated and sys.flags.dont_write_bytecode and Path(sys.executable) == c.PY,
              "pinned isolated interpreter required")
    run()
