#!/usr/bin/env python3
"""Run the requested local acceptance sequence against the installed package."""
import datetime as dt
import fcntl
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess as sp
import sys
import time

from frozen import P3A, P3B
from verify_live import KEYS, heartbeat
from monitor import iso, now_ms

D=Path(__file__).resolve().parent
BASE=Path.home()/"TradingUni"/"experiments"
PAPER=D/"paper_state"
UNIT="gate-moe-paper.service"
SESSION="gate-moe-paper"

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def execute(args,timeout,check=True):
    return sp.run(args,cwd=D,timeout=timeout,check=check,stdout=sp.PIPE,stderr=sp.STDOUT,text=True)

def active():
    try:
        p=heartbeat(PAPER)
        return p if p.get("worker_pid") else None
    except Exception:
        return None

def backend():
    if shutil.which("systemctl") and execute(["systemctl","--user","show","--property=Version","--value"],8,False).returncode==0:
        return "systemd"
    if shutil.which("tmux"):
        return "tmux"
    raise RuntimeError("no functioning user systemd instance or tmux session manager")

def preflight():
    require(D==BASE/"gate_moe_forward","use only the installed gate_moe_forward directory")
    require(shutil.disk_usage(D).free>2*1024**3,"low disk space for initial capture")
    require(sys.version_info>=(3,11),"Python 3.11 or newer required")
    if shutil.which("timedatectl"):
        q=execute(["timedatectl","show","--property=NTPSynchronized","--value"],8,False)
        if q.returncode==0 and q.stdout.strip()=="yes":
            return "timedatectl synchronized"
    if shutil.which("chronyc"):
        q=execute(["chronyc","tracking"],8,False)
        if q.returncode==0 and any("Leap status" in s and "Normal" in s for s in q.stdout.splitlines()):
            return "chrony synchronized"
    raise RuntimeError("cannot confirm host clock synchronisation with timedatectl or chronyc")

def service_running():
    if shutil.which("systemctl"):
        p=execute(["systemctl","--user","show","--property=ActiveState","--value",UNIT],8,False)
        if p.returncode==0 and p.stdout.strip() not in ("inactive","failed"):
            return True
    if shutil.which("tmux"):
        if execute(["tmux","has-session","-t","="+SESSION],8,False).returncode==0:
            return True
    return False

def start(which):
    require(not active() and not service_running(),"refusing duplicate start")
    if which=="systemd":
        dst=Path.home()/".config/systemd/user"/UNIT
        dst.parent.mkdir(parents=True,exist_ok=True)
        desired=(D/UNIT).read_bytes()
        require(not dst.is_symlink(),"existing service symlink conflict")
        if dst.exists():
            require(dst.read_bytes()==desired,"unit conflict")
        else:
            with dst.open("xb") as f:
                f.write(desired)
        execute(["systemctl","--user","daemon-reload"],30)
        loaded=execute(["systemctl","--user","show",UNIT,"--property=FragmentPath","--value"],10)
        require(Path(loaded.stdout.strip())==dst,"different unit loaded")
        require(not execute(["systemctl","--user","show",UNIT,"--property=DropInPaths","--value"],10).stdout.strip(),"review service drop-ins first")
        execute(["systemctl","--user","enable","--now",UNIT],60)
        print("Worker managed by systemd. Logs: journalctl --user -fu gate-moe-paper.service",flush=True)
    else:
        execute(["tmux","new-session","-d","-s",SESSION,"-c",str(D),"exec ./moe paper >>worker.log 2>&1"],10)
        print("Worker managed by tmux. Logs: tail -F worker.log",flush=True)

def verify_ready():
    print("Waiting for fresh paper heartbeat.",flush=True)
    start=time.monotonic()
    status=None
    while time.monotonic()-start<180:
        status=active()
        if status:
            break
        time.sleep(2)
    require(status,"no live worker heartbeat within 180 seconds, inspect the service logs")
    info=json.loads((PAPER/"panel.json").read_text())
    if not info.get("first_decision_utc"):
        require(set(info["accounts"])==KEYS and all(a["position"]==0 and a["cash"]==10000.0 for a in info["accounts"].values()),"invalid initial panel")
    show=execute(["./moe","view","--once"],20).stdout
    require("PAPER" in show and "STOPPED" not in show and "STALE WORKER" not in show,"viewer failed")
    time.sleep(1)
    newer=heartbeat(PAPER)
    require(newer["slot_ms"]>status["slot_ms"] and newer["worker_pid"]==status["worker_pid"],"viewer independence failed")
    print("Paper writer PID",newer["worker_pid"],"has 18 accounts. T0 verification pending.",flush=True)
    print("Separate terminal: cd ~/TradingUni/experiments/gate_moe_forward && ./moe view",flush=True)
    deadline=time.monotonic()+7200
    while True:
        t=heartbeat(PAPER)
        if t["stage"]=="ready":
            break
        print(iso(now_ms()),t["stage"],"continuous slots",t.get("valid_slots",0),"/ 18001",flush=True)
        require(time.monotonic()<deadline,"no verified first decision after two hours, worker left unchanged for diagnosis")
        time.sleep(30)
    result=execute([sys.executable,"-Bu","verify_live.py","--wait","10"],240)
    check=json.loads(result.stdout)
    require(check["status"]=="verified" and check["accounts"]==18,"initial verification failed")
    print("FIRST_INFERENCE_VERIFIED",json.dumps(check),flush=True)
    return check

def runlog(args,name,timeout,logdir):
    with (logdir/name).open("x") as f:
        p=sp.run(args,cwd=D,stdout=f,stderr=sp.STDOUT,timeout=timeout)
    raw=(logdir/name).read_text()
    if p.returncode:
        print(raw[-1600:],file=sys.stderr)
        raise RuntimeError("check failed, see private "+str(logdir/name))
    return raw

def main():
    os.umask(0o077)
    require(D==BASE/"gate_moe_forward","incorrect install directory")
    private=D/"private"
    private.mkdir(exist_ok=True,mode=0o700)
    mutex=(private/"resume.lock").open("a+")
    fcntl.flock(mutex,fcntl.LOCK_EX|fcntl.LOCK_NB)
    stamp=dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    logdir=private/("resume-"+stamp)
    logdir.mkdir()
    print("Private checks:",logdir,flush=True)
    if active():
        print("Matching paper worker detected. Rechecking without relaunch.",flush=True)
    else:
        require(not service_running(),"another service exists, review it before launch")
        require(not (PAPER/"paper.sqlite3").exists(),"existing paper history, use the documented resume procedure instead of a new launch")
        clock=preflight()
        which=backend()
        os.environ["PHASE3A_ZIP"]=str(BASE/P3A/"phase3a_four_expert_review_small.zip")
        os.environ["PHASE3B_ZIP"]=str(BASE/P3B/"phase3b_joint_moe_review_small.zip")
        print("Checking tests, directional weights and 2025 forecasts.",flush=True)
        tests=runlog(["./moe","tests"],"tests.log",180,logdir)
        require(tests.strip().splitlines()[-1]=="OK" and " ... skipped " not in tests.lower(),"tests skipped or incomplete")
        runlog(["./moe","demo"],"demo.log",30,logdir)
        out=runlog(["./moe","check"],"parity.log",300,logdir)
        rows=json.loads(out.split("DEVELOPMENT PARITY PASSED ")[-1])
        require(len(rows)==6 and {(p["run"],p["seed"]) for p in rows}=={(run,s) for run in (P3A,P3B) for s in (42,43,44)},"missing historical parity check")
        print("Historical checks passed. Starting 90-second pilot, lock, shutdown and restart checks.",flush=True)
        runlog([sys.executable,"-Bu","verify_pilot.py","--parent",str(logdir)],"pilot.log",240,logdir)
        require(len(list(logdir.glob("pilot-*/passed.json")))==1,"missing pilot receipt")
        freeze=dict(frozen_utc=iso(now_ms()),clock=clock,backend=which,accounts=sorted(KEYS),cash_each=10000,
                    primary="N minus A",T0="first live on-time simultaneous decision",
                    monitoring="exploratory forward, never pooled with untouched historical holdout",
                    reviews_days=[30,90],version=platform.python_version(),
                    packages={n:importlib.metadata.version(n) for n in ("numpy","scipy","torch","websockets")},
                    sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
                            [*D.glob("*.py"),D/"moe",D/UNIT,D/"Gate_MoE_Forward_Codex.md"]})
        (logdir/"prelaunch.json").write_text(json.dumps(freeze,indent=2))
        print("Pilot passed. Starting paper worker.",flush=True)
        start(which)
    check=verify_ready()
    (logdir/"first_inference.json").write_text(json.dumps(check,indent=2))
    print("Live acceptance complete. Paper service left running.",flush=True)

if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        print("INCOMPLETE:",exc,file=sys.stderr)
        if isinstance(exc,sp.CalledProcessError) and exc.stdout:
            print(exc.stdout[-1000:],file=sys.stderr)
        sys.exit(1)
