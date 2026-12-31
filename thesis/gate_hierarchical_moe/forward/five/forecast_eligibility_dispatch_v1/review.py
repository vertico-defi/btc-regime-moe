"""Postflight only. No path here invokes capture or grants approval."""
from collections import Counter
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from dispatch_once import DIGEST, PLAN, digest
from statistics_report import summarize

PRIVATE = HERE/"private"
DATA = PLAN/"private"
RUN = DATA/"public"
UNIT = "gate-eligibility24-20270101.service"
CHECKOUT = HERE.parent/"publication-checkout"
DEST = Path("thesis/gate_hierarchical_moe/forward/five/forecast_eligibility_dispatch_v1")
START = 1798761600000

def read(path):
    return json.loads(path.read_bytes())

def save(path, data):
    tmp = path.with_suffix(".writing")
    with tmp.open("w") as f:
        json.dump(data,f,sort_keys=True,indent=2,allow_nan=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp,path)

def health():
    result = {"samples":0,"guard_alert_samples":{}}
    counts = Counter()
    for path in sorted(DATA.glob("public*-health-*.jsonl")):
        with path.open() as f:
            for line in f:
                if not line.endswith("\n"):
                    break
                r = json.loads(line)
                result["samples"] += 1
                counts.update(r["alerts"])
                for key,value,fn in (("minimum_free_bytes",r["free"],min),("minimum_available_memory_kib",r["mem_kib"],min),
                                     ("peak_public_bytes",r["public_bytes"],max),("peak_qualification_bytes",r["combined_qualification_bytes"],max),
                                     ("maximum_memory_psi_some",r["memory_psi"][0],max),("maximum_io_psi_some",r["io_psi"][0],max)):
                    result[key] = fn(result.get(key,value),value)
    result["guard_alert_samples"] = dict(counts)
    return result

def prefix():
    existing = sorted(DATA.glob("prefix-review-*.json"))
    if existing:
        return read(existing[-1]),"verified prefix"
    if not (RUN/"run.json").is_file() or not (RUN/"fixture/tmp/synthetic/shadow/paper.sqlite3").is_file():
        return None,"no auditable closed journal"
    if (PRIVATE/"prefix-verification-failed").exists():
        return None,"prefix verification failed; private evidence retained"
    log = PRIVATE/f"prefix-attempt-{time.time_ns()}.log"
    with log.open("xb") as f:
        result = subprocess.run([sys.executable,"-IB",str(PLAN/"guard.py"),"audit-prefix"],stdout=f,stderr=f)
    if result.returncode:
        # Retry only guarded postflight when transient prerequisites permit it.
        detail = log.read_text(errors="replace")[-4096:]
        if any(s in detail for s in ("disposable guard stop","host prerequisites","BlockingIOError")):
            return None,"prefix audit deferred by guarded prerequisites"
        (PRIVATE/"prefix-verification-failed").touch(exist_ok=False)
        return None,"prefix verification failed; private evidence retained"
    return read(max(DATA.glob("prefix-review-*.json"))),"verified prefix"

def sync_checkout(rel):
    git = ["git","-C",str(CHECKOUT)]
    remote = subprocess.check_output([*git,"ls-remote","--heads","origin","refs/heads/main"],text=True).split()[0]
    head = subprocess.check_output([*git,"rev-parse","HEAD"],text=True).strip()
    if head == remote:
        return
    subprocess.run([*git,"fetch","--no-tags","origin","refs/heads/main"],check=True)
    if subprocess.check_output([*git,"rev-parse","FETCH_HEAD"],text=True).strip()!=remote:
        raise RuntimeError("remote changed during publication preparation")
    if subprocess.run([*git,"merge-base","--is-ancestor",head,remote]).returncode != 0:
        return  # The scoped publisher checks a pending local delivery.
    if subprocess.check_output([*git,"status","--porcelain"]).strip():
        raise RuntimeError("publication checkout has outstanding changes")
    subprocess.run([*git,"merge","--ff-only",remote],check=True)

def disposition(status):
    invocation = status.get("INVOCATION_ID")
    if not invocation or len(invocation)!=32 or any(c not in "0123456789abcdef" for c in invocation):
        return "no attributable service exit receipt"
    if status.get("SERVICE_RESULT")=="success":
        return "sealed guard exited successfully"
    messages = subprocess.check_output(["journalctl","--user","-u",UNIT,"_SYSTEMD_INVOCATION_ID="+invocation,
                                        "--no-pager","-o","cat","-n","80"],text=True,errors="replace")
    classes = ("outside protected launch window","host prerequisites","capture unavailable","host protection",
               "archive byte cap","production_missed","disposable guard stop","missing first resource sample",
               "comparison worker unavailable","strict capture sequence","forecast closure","capture completion",
               "E failed to establish restricted role","source binding","unexpected venue","clock discontinuity")
    matched = [name for name in classes if name in messages]
    return ", ".join(matched) if matched else "initiating cause unresolved; private journal retained"

def publish(report):
    rel = DEST/"RESULTS.json"
    sync_checkout(rel)
    target = CHECKOUT/rel
    target.parent.mkdir(exist_ok=True,parents=True)
    save(target,report)
    allow = PRIVATE/"aggregate-allowlist.json"
    save(allow,[rel.as_posix()])
    command = ["/usr/bin/python3","-B",str(CHECKOUT/"thesis/publication/publish.py"),"--checkout",str(CHECKOUT),"--allowlist",str(allow)]
    subprocess.run([*command,"--dry-run"],check=True)
    delivery = json.loads(subprocess.check_output([*command,"--message","Report registered forecast comparison and verified coverage"]))
    remote = subprocess.check_output(["git","-C",str(CHECKOUT),"ls-remote","--heads","origin","refs/heads/main"],text=True).split()[0]
    blob = subprocess.check_output(["git","-C",str(CHECKOUT),"show",remote+":"+rel.as_posix()])
    if blob != target.read_bytes():
        raise ValueError("published aggregate readback mismatch")
    save(PRIVATE/"publication.json",{"remote":remote,"sha256":digest(target),"workflow":delivery})

def main():
    if time.time()*1000 < START-30000 or (PRIVATE/"completed.json").exists():
        return
    state = subprocess.check_output(["systemctl","--user","show",UNIT,"--property=ActiveState","--value"],text=True).strip()
    if state not in ("failed","inactive"):
        return
    if digest(PLAN/"proposal.json") != DIGEST or any(digest(PLAN/k)!=v for k,v in read(PLAN/"proposal.json")["sources"].items()):
        raise ValueError("unapproved audit source")
    # Once the scientific result is sealed a failed Git delivery can only republish that file.
    pending = PRIVATE/"verified-result.json"
    if pending.exists():
        out = read(PRIVATE/"report.json")
        if digest(PRIVATE/"report.json")!=read(pending)["sha256"]:
            raise ValueError("closed report changed")
        publish(out)
        save(PRIVATE/"completed.json",{"classification":out["classification"],"audit_status":out["audit_status"],"result_sha256":digest(PRIVATE/"report.json")})
        return
    ticket = PRIVATE/"dispatch-once.json"
    status = {}
    if ticket.exists():
        r = read(ticket)
        if r["plan"]!=DIGEST: raise ValueError("unexpected dispatch identity")
        path = PRIVATE/("exit-"+r["invocation"]+".json")
        if path.is_file(): status = read(path)
    resources = health()
    complete = status.get("SERVICE_RESULT")=="success" and (RUN/"analysis.json").is_file()
    if complete:
        audit, message = read(RUN/"analysis.json"), "full sealed postflight completed"
    else:
        audit, message = prefix()
    out = {"proposal_sha256":DIGEST,"start_utc":"2027-01-01T00:00:00Z","end_exclusive_utc":"2027-01-02T00:00:00Z",
           "scheduled_minutes":1440,"nominal_post_warmup_minutes":1410,"classification":"complete" if complete else "incomplete",
           "dispatch_ticket_recorded":ticket.exists(),"grant_consumed":(DATA/"launch-consumed.json").is_file(),
           "service_result":status.get("SERVICE_RESULT"),"observed_exit_class":disposition(status),"audit_status":message,"guard":resources,
           "unit_accounting":{k:int(v) for k,v in status.get("accounting",{}).items() if k in
                              ("CPUUsageNSec","MemoryPeak","IOReadBytes","IOWriteBytes") and v.isdigit() and int(v)<2**64-1}}
    if audit is not None:
        meta = read(RUN/"run.json")
        if meta["start"]!=START or meta["mode"]!="public" or meta["count"]!=864000:
            raise ValueError("wrong generation")
        out["audit"] = audit
        out["forecast_statistics"] = summarize(RUN,audit,complete)
        if not complete:
            out["outside_common_proof_slots"] = 864000-audit["fully_proved_common_slots"]
    else:
        out["outside_common_proof_slots"] = 864000
        out["forecast_statistics"] = {"unverified_scheduled_minutes":1440,"unverified_post_warmup_minutes":1410}
    out["recommendation"] = ("Further isolated forecast qualification is supported by a measured timely availability gain with verified replay and accounting."
                             if complete and out["forecast_statistics"]["gain_pp_full_interval"]>0 else
                             "This interval does not establish a timely availability gain supporting advancement." if complete else
                             "Incomplete comparison. The evidence cannot establish a full-day improvement or support advancement on that basis.")
    save(PRIVATE/"report.json",out)
    if "deferred" not in message:
        save(pending,{"sha256":digest(PRIVATE/"report.json")})
    publish(out)
    if "deferred" not in message:
        save(PRIVATE/"completed.json",{"classification":out["classification"],"audit_status":message,"result_sha256":digest(PRIVATE/"report.json")})

if __name__=="__main__":
    with (PRIVATE/"review.lock").open("a") as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        main()
