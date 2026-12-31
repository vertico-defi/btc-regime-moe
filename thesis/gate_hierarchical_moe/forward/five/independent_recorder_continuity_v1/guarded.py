"""Run only explicitly named disposable fixtures under the established resource watcher."""
from pathlib import Path
import fcntl, hashlib, json, os, signal, subprocess, sys, time
out=Path(__file__).resolve().parent
old=out.parent/'recorder_recovery_20261230T202604Z'
project=out.parent.parents[1]
sys.path.insert(0,str(old))
from host_health import Health,Watch
def main():
    os.umask(0o077)
    name=sys.argv[1]
    assert name in ('authentication','deterministic','analyze','paced','faults','recovery','transport','shadow-fixture','shadow-public','audit-fixture','overflow-stop')
    lock=(out/'private/driver.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    sys.path.insert(0,str(project/'experiments/gate_moe_forward_five/src'))
    from five_pilot_plan import evaluate
    ev=evaluate()
    assert all(ev['checks'].values()) and ev['reserve_bytes']>=20*1024**3
    budget=256*1024**2
    h=Health(project,max(ev['required_free_bytes'],32914573422)+budget)
    h.budget_root=out,budget
    p=out/'private'/f'{name}-health-{time.time_ns()}.jsonl'
    watcher=Watch(h,p)
    try:
        dest=out/'private'/name
        if name in ('shadow-public','shadow-fixture'):
            public=name=='shadow-public'
            if public:
                plan=out/'shadow-proposal.json'
                assert len(sys.argv)==3 and hashlib.sha256(plan.read_bytes()).hexdigest()==sys.argv[2]
                proposal=json.loads(plan.read_bytes())
                for filename,digest in proposal['bound_files'].items():
                    assert Path(filename).name==filename and hashlib.sha256((out/filename).read_bytes()).hexdigest()==digest
                assert not (out/'private/shadow-public').exists()
                subprocess.run([sys.executable,'-I','-B',str(out/'authenticate.py')],check=True)
                subprocess.run([sys.executable,'-I','-B',str(out/'production.py')],check=True)
            watcher.check()
            os.environ['FIVE_SHADOW_GUARDED']='1'
            cmd=[out/'shadow_trial.py','public' if public else 'fixture']
        elif name=='overflow-stop':cmd=[out/'overflow_stop.py']
        elif name=='audit-fixture':cmd=[out/'audit_fixture.py']
        elif name=='authentication':
            cmd=[out/'authenticate.py']
        elif name=='deterministic':cmd=[out/'qualification.py']
        elif name=='analyze':cmd=[out/'analyze.py']
        elif name=='transport':cmd=[out/'transport_test.py']
        elif name=='recovery':cmd=[out/'recovery.py']
        elif name=='paced':cmd=[out/'paced.py']
        else:
            dest.mkdir()
            cmd=[old/'process_faults.py',project,dest]
        watcher.check()
        with (out/'private'/f'{name}-stdout-{time.time_ns()}.txt').open('x') as stdout,(out/'private'/f'{name}-stderr-{time.time_ns()}.txt').open('x') as stderr:
            child=subprocess.Popen([sys.executable,'-I','-B',*map(str,cmd)],stdout=stdout,stderr=stderr,start_new_session=True)
            while child.poll() is None:
                try:watcher.check()
                except BaseException:
                    os.killpg(child.pid,signal.SIGTERM)
                    child.wait(timeout=10)
                    raise
                time.sleep(.15)
            assert child.returncode==0,stderr.name
        watcher.check()
        if name=='shadow-public':
            subprocess.run([sys.executable,'-I','-B',str(out/'production.py')],check=True)
            watcher.check()
    finally:watcher.close()
if __name__=='__main__':main()
