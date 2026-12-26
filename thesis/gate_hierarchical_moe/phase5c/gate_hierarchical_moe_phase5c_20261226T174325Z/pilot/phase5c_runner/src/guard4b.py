"""One detached Linux supervisor for historical Phase 4A workloads.

Only launch the worker in a new session. Never send a signal using a saved
PID or a service PID. The owned Popen handle and Linux birth time must both
match before signaling the child's private process group. For the unrelated
forward monitor this file uses OS metadata plus panel file *stat* only.
"""
from __future__ import annotations

import argparse
import ctypes
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time

GIB = 1024**3
POLL = 2.
FRESH = 3.
STABLE = 3
PROGRAM = "pipeline4a.py"
TASKS = {"start": "run", "resume": "run", "verify": "verify", "rehearsal":"rehearsal",
         "archive": "archive", "publish": "publish", "report":"report", "support":"support", "inputcheck":"inputcheck", "test":"test", "gridcheck":"gridcheck", "controlpilot":"controlpilot", "p20pilot":"p20pilot", "baseline":"baseline", "provenance":"provenance", "scalercheck":"scalercheck", "labelaudit":"labelaudit", "recoverycheck":"recoverycheck", "commoncheck":"commoncheck"}
UNIT = "gate-moe-paper.service"


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def identity(pid, proc=Path("/proc")):
    """Return immutable boot-relative start time plus current Linux state."""
    try:
        # Field 3 is state, 4 parent, 5 process group, 6 session, 22 starttime.
        fields = (proc / str(pid) / "stat").read_text().rsplit(")", 1)[1].split()
        return dict(pid=int(pid), state=fields[0], parent=int(fields[1]),
                    group=int(fields[2]), session=int(fields[3]), ticks=int(fields[19]))
    except (OSError, ValueError, IndexError):
        return None


def service():
    """Only request unit state and service PID. No journal or unit edits."""
    try:
        result = subprocess.run(
            ["systemctl", "--user", "show", "-p", "LoadState", "-p", "ActiveState",
             "-p", "MainPID", UNIT], stdin=subprocess.DEVNULL, capture_output=True,
            text=True, timeout=1)
        fields = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
        if fields.get("LoadState") == "loaded":
            return fields.get("ActiveState"), int(fields.get("MainPID", "0"))
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass
    return None, 0


def _paper(pid, live, proc):
    """Match the worker, never log arguments or inspect a database."""
    p = proc / str(pid)
    try:
        if p.stat().st_uid != os.getuid() or os.readlink(p / "cwd") != str(live):
            return False
        args = (p / "cmdline").read_bytes().split(b"\0")
        return any(Path(os.fsdecode(a)).name == "monitor.py" and b == b"paper"
                   for a, b in zip(args, args[1:]))
    except OSError:
        return False


def _pressure(path):
    try:
        values = {row.split()[0]: float(row.split()[1].split("=")[1])
                  for row in path.read_text().splitlines()}
        return [values.get("some"), values.get("full")]
    except (OSError, IndexError, ValueError):
        return [None, None]


def _fields(path, keys):
    result = {}
    try:
        for line in path.read_text().splitlines():
            segments = line.split()
            if len(segments) < 2:
                continue
            k, val = segments[:2]
            k = k.rstrip(":")
            if k in keys:
                result[k] = int(val)
    except (OSError, ValueError):
        pass
    return result


class Probe:
    def __init__(self, root, ex, proc=Path("/proc")):
        self.root, self.proc = Path(root), Path(proc)
        self.live = Path(ex).resolve()/"gate_moe_forward"
        self.macro = Path(ex).resolve()/"macrohft_benchmark"
        self.last = self.swap = None
        self.refresh = 0.
        self.monitor = 0
        self.metadata = {}

    def discover(self):
        state, preferred = service()
        found, macro = [], []
        for p in self.proc.iterdir():
            if not p.name.isdigit():
                continue
            try:
                if p.stat().st_uid != os.getuid():
                    continue
                cwd = os.readlink(p / "cwd")
            except OSError:
                continue
            if cwd == str(self.live) and _paper(int(p.name), self.live, self.proc):
                found.append(int(p.name))
            if cwd == str(self.macro) or cwd.startswith(str(self.macro)+"/"):
                macro.append(int(p.name))
        # Service MainPID can be a wrapper. An exact process match plus fresh
        # heartbeat is also valid when no user service manager is available.
        self.monitor = preferred if preferred in found else (found[0] if found else 0)
        self.metadata = dict(service_state=state, service_main_pid=preferred,
                             monitor_count=len(found), macro_cwd_count=len(macro))
        self.refresh = time.monotonic() + 30

    def read(self):
        if time.monotonic() >= self.refresh or not _paper(self.monitor, self.live, self.proc):
            self.discover()
        info = identity(self.monitor, self.proc)
        pid = (self.monitor, info["ticks"]) if info else None
        alerts, missing = [], []
        if not info or info["state"] in ("Z", "T", "X", "t") or self.metadata["monitor_count"] != 1:
            alerts.append("paper_process_unconfirmed")
        if self.last is not None and pid != self.last:
            alerts.append("paper_identity_changed")
        self.last = pid
        try:
            panel = (self.live / "paper_state/panel.json").stat(follow_symlinks=False)
            age = round(time.time()-panel.st_mtime, 3) if stat.S_ISREG(panel.st_mode) else None
        except OSError:
            age = None
        if age is None or not 0 <= age <= FRESH:
            alerts.append("missing_or_stale_panel_stat")
        mem = _fields(self.proc/"meminfo", ("MemAvailable",)).get("MemAvailable")
        swap = _fields(self.proc/"vmstat", ("pswpin","pswpout"))
        counters = tuple(swap.values()) if len(swap)==2 else None
        if counters is not None and self.swap is not None and counters != self.swap:
            alerts.append("swap_activity")
        if counters is None:
            missing.append("swap")
        self.swap = counters
        io = _pressure(self.proc/"pressure/io")
        ram = _pressure(self.proc/"pressure/memory")
        for kind, values, some, full in (("io", io, 20, 5), ("memory", ram, 5, 1)):
            if None in values:
                missing.append(kind+"_psi")
            if (values[0] or 0) >= some or (values[1] or 0) >= full:
                alerts.append(kind+"_pressure")
        if mem is None or mem < 2 * GIB // 1024:
            alerts.append("memory_headroom")
        free = shutil.disk_usage(self.root).free
        # Five GiB protected plus one GiB for existing logging. The pipeline
        # must independently budget the workload before production.
        reserve=self.root/"space_budget.json"
        budget=int(json.loads(reserve.read_text())["reserve_bytes"]) if reserve.is_file() else 0
        if free < 6*GIB+max(0,budget):
            alerts.append("disk_headroom")
        return dict(**self.metadata, monitor_pid=self.monitor or None,
                    monitor_start_ticks=pid[1] if pid else None, panel_age_s=age,
                    mem_available_kib=mem, free_bytes=free, io_psi=io, memory_psi=ram,
                    swap_pages=counters, warnings=missing, alerts=alerts)


def _open(path):
    fd = os.open(path, os.O_CREAT | os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW, 0o600)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_uid!=os.getuid():
        os.close(fd)
        raise ValueError("unsafe log or lock")
    return os.fdopen(fd, "a", encoding="utf-8")


def _atomic(path, text):
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".op-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def _resources(pid):
    row = _fields(Path("/proc")/str(pid)/"status", ("VmRSS","VmHWM"))
    row.update(_fields(Path("/proc")/str(pid)/"io", ("read_bytes","write_bytes")))
    return row


class Journal:
    def __init__(self, root, task, io_idle):
        self.root = root
        self.prefix = "trace_" if task == "trace" else ""
        self.last_state = None
        self.last_record = 0
        pid = os.getpid()
        self.base = dict(supervisor_pid=pid, supervisor_start_ticks=identity(pid)["ticks"],
                         started_utc=utc(), task=task, poll_seconds=POLL, idle_io=io_idle,
                         scope="OS identity and panel mtime only, feed and accounts unverified")
        self.pauses = 0
        self.usage = {}

    def save(self, state, sample, proc, code=None):
        now = time.monotonic()
        if proc is not None and proc.returncode is None:
            self.usage.update(_resources(proc.pid))
        change = (state, tuple(sample.get("alerts", [])))
        if self.last_state == change and now-self.last_record < 15:
            return
        if state == "paused" and (self.last_state is None or self.last_state[0] != "paused"):
            self.pauses += 1
        row = dict(**self.base, utc=utc(), state=state, sample=sample, returncode=code,
                   worker_pid=proc.pid if proc is not None else None,
                   worker_start_ticks=getattr(proc, "birth", None),
                   pauses=self.pauses, worker_resources=self.usage)
        text = json.dumps(row, allow_nan=False, sort_keys=True) + "\n"
        _atomic(self.root / (self.prefix+"operational.json"), text)
        with _open(self.root / "logs" / (self.prefix+"health.jsonl")) as stream:
            stream.write(text)
        if self.last_state != change:
            print(row["utc"], state, "worker", row["worker_pid"], "alerts", row["sample"].get("alerts"),
                  "returncode", code, flush=True, file=sys.stderr)
        self.last_state, self.last_record = change, now


def _signal_owned(p, sig):
    if p.poll() is not None:
        return False
    info = identity(p.pid)
    if not info or not (info["parent"] == os.getpid() and info["ticks"] == p.birth
                        and info["session"] == info["group"] == p.pid != os.getpgrp()):
        raise RuntimeError("unverified historical child identity, signal refused")
    # This is our unreaped direct child, with its own session. PID reuse
    # cannot occur until this supervisor reaps it.
    try:
        os.killpg(p.pid, sig)
    except ProcessLookupError:
        return False
    return True


def _launch(args, kit, lockfd, iohint):
    # The supervisor is single-threaded. On Linux, request child shutdown
    # if this supervisor dies abruptly (e.g. power/session interruption).
    supervisor = os.getpid()
    prctl = ctypes.CDLL(None, use_errno=True).prctl

    def prepare():
        if prctl(1, signal.SIGKILL, 0, 0, 0) != 0 or os.getppid() != supervisor:
            os._exit(125)
        os.nice(max(0, 15-os.getpriority(os.PRIO_PROCESS, 0)))

    env = dict(os.environ, PHASE4A_GUARD_PID=str(supervisor))
    p = subprocess.Popen([*iohint, *args], cwd=kit, stdin=subprocess.DEVNULL, env=env,
                         start_new_session=True, pass_fds=(lockfd,), preexec_fn=prepare)
    info = identity(p.pid)
    if not info:
        raise RuntimeError("historical worker identity missing")
    p.birth = info["ticks"]
    return p


def _finish(p):
    if _signal_owned(p, signal.SIGTERM):
        _signal_owned(p, signal.SIGCONT)
    try:
        p.wait(timeout=15)
    except subprocess.TimeoutExpired:
        _signal_owned(p, signal.SIGKILL)
        p.wait(timeout=5)


def monitor(probe, journal, launch, stopping):
    """Poll and act only on the process returned by launch, never on a service."""
    child = None
    paused = False
    streak = 0
    sample = {}
    try:
        while not stopping():
            sample = probe.read()
            ok = not sample["alerts"]
            streak = streak + 1 if ok else 0
            if child is None:
                if streak >= STABLE:
                    journal.save("prelaunch", sample, None)
                    child = launch()
                else:
                    journal.save("waiting" if not ok else "checking", sample, None)
            if child is not None:
                code = child.poll()
                if code is not None:
                    journal.save("exited" if code==0 else "failed", sample, child, code)
                    return code
                if not ok and not paused:
                    paused = _signal_owned(child, signal.SIGSTOP)
                elif paused and streak >= STABLE:
                    if _signal_owned(child, signal.SIGCONT):
                        paused = False
                journal.save("paused" if paused else "running", sample, child)
            time.sleep(POLL)
        journal.save("interrupted", sample, child)
        return 130
    except BaseException:
        journal.save("guard_error", sample, child)
        raise
    finally:
        if child is not None and child.poll() is None:
            _finish(child)


def _idle_io():
    exe = shutil.which("ionice")
    if exe:
        try:
            ret = subprocess.run([exe, "-c", "3", "true"], timeout=2, capture_output=True)
            if ret.returncode == 0:
                return [exe, "-c", "3"]
        except (OSError, subprocess.TimeoutExpired):
            pass
    return []


def _prepare(root):
    for name in ("logs", "tmp", "tmp/mpl", "tmp/cache"):
        p = root / name
        p.mkdir(mode=0o700, exist_ok=True)
        if p.resolve() != root.resolve()/name or not p.is_dir():
            raise ValueError("unsafe operational directory")
    os.environ.update(TMPDIR=str(root/"tmp"), MPLCONFIGDIR=str(root/"tmp/mpl"),
                      XDG_CACHE_HOME=str(root/"tmp/cache"), GIT_TERMINAL_PROMPT="0")


def current(root):
    path = root / "operational.json"
    if not path.exists():
        return {"state":"not_started"}
    if path.is_symlink():
        raise ValueError("unsafe operational record")
    state = json.loads(path.read_text())
    for name in ("supervisor", "worker"):
        pid = state.get(name+"_pid")
        p = identity(pid) if pid else None
        state[name+"_present"] = bool(p and p["state"] != "Z"
                                      and p["ticks"] == state.get(name+"_start_ticks"))
    return state


def start(root, ex, kit, task, extra=()):
    if (root.resolve() not in kit.resolve().parents and root.resolve()!=kit.resolve()
            or root.is_symlink() or root.resolve().parent!=ex.resolve()):
        raise ValueError("unsafe historical kit or workspace")
    script = kit/"src"/PROGRAM
    if not script.is_file() or script.resolve() != kit.resolve()/"src"/PROGRAM:
        raise ValueError("missing historical pipeline or unsafe program path")
    _prepare(root)
    with _open(root/"guard.lock") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(json.dumps({"state": "already_locked", "last": current(root)}))
            return 3
        if task == "trace":
            io = _idle_io()
            args = [sys.executable, "-Bu", str(kit/"src"/PROGRAM), task, *extra]
            return monitor(Probe(root, ex), Journal(root, task, bool(io)),
                           lambda:_launch(args, kit, lock.fileno(), io), lambda:False)
        with _open(root/"logs/progress.log") as log:
            pid = os.fork()
            if pid:
                # The inherited descriptor retains the exclusive lock.
                print(json.dumps(dict(state="supervisor_spawned", supervisor_pid=pid,
                                      task=task, status=str(root/"operational.json"))))
                return 0
            os.setsid()
            with open(os.devnull, "rb") as null:
                os.dup2(null.fileno(), 0)
            for fd in (1, 2):
                os.dup2(log.fileno(), fd)
            os.chdir(kit)
            stop = []

            def stopped(signum, frame):
                stop.append(signum)

            signal.signal(signal.SIGTERM, stopped)
            signal.signal(signal.SIGINT, stopped)
            signal.signal(signal.SIGHUP, signal.SIG_IGN)
            io = _idle_io()
            journal = Journal(root, task, bool(io))
            args = [sys.executable, "-Bu", str(kit/"src"/PROGRAM), task]
            return monitor(Probe(root, ex), journal,
                           lambda:_launch(args, kit, lock.fileno(), io), lambda:bool(stop))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["status", "trace", "inspect", *TASKS])
    parser.add_argument("extra", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.command=="inspect": args.command="trace"
    if args.extra and args.command != "trace":
        parser.error("only trace accepts additional arguments")
    if sys.platform != "linux" or not __debug__:
        raise RuntimeError("Linux and enabled checks are required")
    os.umask(0o077)
    sys.dont_write_bytecode = True
    os.environ.update(OMP_NUM_THREADS="1", MKL_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
                      NUMEXPR_NUM_THREADS="1", VECLIB_MAXIMUM_THREADS="1", BLIS_NUM_THREADS="1",
                      PYTHONDONTWRITEBYTECODE="1", CUDA_VISIBLE_DEVICES="")
    from inputs4a import ROOT, EX, KIT, RUN
    if ROOT.name!=RUN:raise RuntimeError("wrong Phase 4A directory")
    if not ROOT.is_dir() or ROOT.resolve().parent != EX.resolve() or ROOT.is_symlink():
        raise RuntimeError("missing or unsafe Phase 4A workspace")
    if ROOT.resolve() not in KIT.resolve().parents and ROOT.resolve() != KIT.resolve():
        raise RuntimeError("kit must reside inside the existing Phase 4A workspace")
    if args.command == "status":
        state=current(ROOT)
        for key in ("phase4a_status","github_status","PHASE4A_COMPLETE"):
            file=ROOT/(key+".json")
            if file.is_file() and not file.is_symlink():state[key]=json.loads(file.read_bytes())
        print(json.dumps(state,indent=2))
        return 0
    if args.command == "trace":
        return start(ROOT, EX, KIT, 'trace', args.extra)
    return start(ROOT, EX, KIT, TASKS[args.command])


if __name__ == "__main__":
    sys.exit(main())
