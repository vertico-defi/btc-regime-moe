"""Exclusive, resumable, one-attempt disposable experiment supervisor."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from host_health import Health,Watch
from delivery import deliver
from report import render
from verify import sha
PRIVATE=HERE/'private'
CFG=json.loads((HERE/'config.json').read_text())
PROJECT=Path.cwd().resolve()
def save(name,value):
    p=PRIVATE/name
    tmp=p.with_suffix('.partial')
    tmp.write_text(json.dumps(value,indent=2,allow_nan=False));tmp.replace(p)
def state(stage,**fields):
    save('status.json',dict(pid=os.getpid(),stage=stage,utc_ms=time.time_ns()//1000000,**fields))
def health():
    sys.path.insert(0,str(PROJECT/'experiments/gate_moe_forward_five/src'))
    from five_pilot_plan import evaluate
    current=evaluate()
    assert current['reserve_bytes']>=CFG['protected_bytes'] and current['required_free_bytes'] is not None
    h=Health(PROJECT,max(CFG['required_free_bytes'],current['required_free_bytes'])+CFG['additional_budget_bytes'])
    h.budget_root=HERE,CFG['additional_budget_bytes']
    return h
def watch(name):
    while True:
        h=health()
        samples=[]
        while len(samples)<3:
            sample=h.read()
            samples.append(sample)
            if sample['alerts']:break
            time.sleep(2)
        if all(not s['alerts'] for s in samples):
            try:return Watch(h,PRIVATE/(name+'-'+str(time.time_ns())+'.jsonl'))
            except RuntimeError as exc:state('waiting for healthy production',next_phase=name,reason=str(exc))
        else:
            state('waiting for healthy production',next_phase=name,alerts=samples[-1]['alerts'])
        with (PRIVATE/'readiness.jsonl').open('a') as log:
            print(json.dumps(samples),file=log)
        time.sleep(10)
def guarded(name,cmd,guard,lock,arm=None):
    state(name)
    guard.check()
    out=PRIVATE/(name+'-stdout.json')
    err=PRIVATE/(name+'-stderr.log')
    with out.open('w') as fout,err.open('w') as ferr:
        with subprocess.Popen(cmd,stdout=fout,stderr=ferr,start_new_session=True,pass_fds=(lock.fileno(),)) as child:
            while child.poll() is None:
                try:guard.check()
                except Exception:
                    if arm:
                        (PRIVATE/arm/'stop-request').touch()
                        child.wait(timeout=12)
                    else:
                        os.killpg(child.pid,signal.SIGTERM)
                        child.wait(timeout=12)
                    raise
                time.sleep(.2)
            if child.returncode:raise RuntimeError(name+' failed: '+err.read_text()[-1200:])
    guard.check()
    return json.loads(out.read_text()) if out.stat().st_size else None
def delivery(stage):
    try:return deliver(stage)
    except Exception as exc:
        save('publication-'+stage+'-error.json',dict(error=str(exc),stage=stage))
def evidence(folder):
    result={}
    for p in sorted(folder.rglob('*')):
        if p.is_file():
            with p.open('rb') as f:result[str(p.relative_to(folder))]=hashlib.file_digest(f,'sha256').hexdigest()
    return result
def main():
    os.umask(0o077)
    lock=(PRIVATE/'driver.lock').open('a')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        print((PRIVATE/'status.json').read_text());return
    if (PRIVATE/'finished.json').exists():
        print((PRIVATE/'finished.json').read_text());return
    exe=[sys.executable,'-I','-B']
    manifest_path=HERE/'checksums.json'
    measured={p.name:sha(p.read_bytes()) for p in sorted(HERE.glob('*.py'))}
    measured.update({n:sha((HERE/n).read_bytes()) for n in ('PROTOCOL.md','config.json')})
    if manifest_path.exists():assert measured==json.loads(manifest_path.read_text())
    else:manifest_path.write_text(json.dumps(measured,indent=2))
    tests_path=HERE/'test-results.json'
    if not tests_path.exists():
        guard=watch('preflight-health')
        try:
            tests={}
            steps=[('authentication','verify.py',[]),('prior_tests','qualify_tests.py',['prior-tests']),('process_faults','process_faults.py',['crash-tests']),
                   ('deadline','deadline_tests.py',['deadline-twins']),('smoke','smoke.py',['smoke'])]
            for name,script,dirs in steps:
                path=PRIVATE/(name+'-pass.json')
                if path.exists():tests[name]=json.loads(path.read_text());continue
                work=[PRIVATE/(d+'-'+str(time.time_ns())) for d in dirs]
                for d in work:d.mkdir()
                tests[name]=guarded(name,exe+[str(HERE/script),str(PROJECT),*map(str,work)],guard,lock)
                save(path.name,tests[name])
            tests_path.write_text(json.dumps(tests,indent=2))
        finally:guard.close()
    tests=json.loads(tests_path.read_text())
    delivery('implementation')
    for n in CFG['arms']:
        f=PRIVATE/n
        seal=PRIVATE/(n+'-evidence.json')
        if seal.exists():
            assert evidence(f)==json.loads(seal.read_text())
            continue
        if not f.exists():
            guard=watch(n+'-driver-health')
            try:guarded('paced-'+n,exe+[str(HERE/'arm.py'),str(PROJECT),str(HERE),n],guard,lock,n)
            except Exception as exc:save(n+'-interruption.json',dict(error=str(exc)))
            finally:guard.close()
        if f.exists():save(seal.name,evidence(f))
    state('reconciliation')
    guard=watch('replay-health')
    try:
        try:
            res=guarded('reconciliation',exe+[str(HERE/'comparison.py'),str(PROJECT),str(PRIVATE)],guard,lock)
        except Exception as exc:
            res={'assessment':'Withhold promotion','verification_failure':str(exc)}
            for n in CFG['arms']:
                f=PRIVATE/n
                if (f/'outcome.json').exists():res[n]=json.loads((f/'outcome.json').read_text())
        final=health().read()
        save('final-health.json',final)
        (HERE/'REPORT.md').write_text(render(res,tests,final))
        (HERE/'results.json').write_text(json.dumps(res,indent=2,allow_nan=False))
    finally:guard.close()
    delivery('final')
    save('finished.json',dict(assessment=res['assessment'],utc_ms=time.time_ns()//1000000))
    state('finished')
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--publish':
        print(json.dumps(deliver(sys.argv[2])))
    else:main()
