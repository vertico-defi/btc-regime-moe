"""Run only this module's disposable socket fixtures under the established health watcher."""
from pathlib import Path
import os
import subprocess
import sys
import time

def main(project, base):
    here=Path(__file__).resolve().parent
    sys.path[:0]=[str(next(base.glob('recorder_recovery_*'))),str(project/'experiments/gate_moe_forward_five/src')]
    from host_health import Health,Watch
    from five_pilot_plan import evaluate
    capacity=evaluate()
    assert all(capacity['checks'].values()) and os.getpriority(os.PRIO_PROCESS,0)==19
    budget=32*1024**2
    health=Health(project,max(32914573422,capacity['required_free_bytes'])+budget)
    health.budget_root=here,budget
    private=here/'private'
    watch=Watch(health,private/('test-health-'+str(time.time_ns())+'.jsonl'))
    import signal
    try:
        proc=subprocess.Popen([sys.executable,'-IB',str(here/'test_candidate.py'),str(base),'-v'],
                              start_new_session=True,env={**os.environ,'TMPDIR':str(private)})
        try:
            while proc.poll() is None:
                watch.check()
                time.sleep(.15)
            watch.check()
            return proc.returncode
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid,signal.SIGTERM)
                proc.wait(timeout=5)
    finally:
        watch.close()

if __name__=='__main__':
    os.umask(0o077)
    sys.exit(main(*(Path(s).resolve() for s in sys.argv[1:])))
