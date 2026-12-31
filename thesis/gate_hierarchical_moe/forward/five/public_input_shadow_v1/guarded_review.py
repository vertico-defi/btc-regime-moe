"""Supervise the read-only, post-trial replay under the existing host and workspace limits."""
from pathlib import Path
import fcntl, json, os, subprocess, sys, time

def main(work):
    here=Path(__file__).resolve().parent
    os.umask(0o077)
    project=work.parents[2]
    sys.path[:0]=[str(work.parent/'recorder_recovery_20261230T202604Z'),str(project/'experiments/gate_moe_forward_five/src')]
    from five_pilot_plan import evaluate
    from host_health import Health,Watch
    plan=evaluate()
    assert all(plan['checks'].values()) and plan['reserve_bytes']>=20*1024**3
    minimum=max(plan['required_free_bytes'],32914573422)+256*1024**2
    health=Health(project,minimum)
    health.budget_root=work,256*1024**2
    with (work/'private/driver.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_SH|fcntl.LOCK_NB)
        initial=health.read()
        if initial['alerts']:raise RuntimeError('read-only review preflight '+str(initial['alerts']))
        watcher=Watch(health,here/('review-health-'+str(time.time_ns())+'.jsonl'))
        try:
            watcher.check()
            current_missed=initial['production_missed']
            with subprocess.Popen([sys.executable,'-I','-B',str(here/'review_trial.py'),str(work),str(here)]) as child:
                try:
                    while child.poll() is None:
                        watcher.check()
                        time.sleep(.25)
                    if child.returncode:raise RuntimeError('read-only review process exited '+str(child.returncode))
                except BaseException:
                    if child.poll() is None:child.terminate()
                    raise
            watcher.check()
            if json.loads(health.panel.read_bytes())['missed']!=current_missed:raise RuntimeError('production missed-slot counter changed during offline review')
        finally:watcher.close()
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
