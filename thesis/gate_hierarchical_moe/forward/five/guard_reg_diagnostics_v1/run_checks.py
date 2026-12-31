"""One guarded pass over authenticated offline fixture inputs."""
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

here=Path(__file__).resolve().parent
def main(project,base,prior):
    sys.path.insert(0,str(prior))
    from host_health import Watch,Health
    from verify import settings
    sys.path.insert(0,str(project/'experiments/gate_moe_forward_five/src'))
    from five_pilot_plan import evaluate
    scope=here/'private'
    cap=evaluate()
    assert cap['reserve_bytes']>=20*1024**3 and all(cap['checks'].values())
    budget=192*1024**2
    h=Health(project,max(32914573422,cap['required_free_bytes'])+budget)
    h.budget_root=here,budget
    path=scope/('checks-health-'+str(time.time_ns())+'.jsonl')
    guard=Watch(h,path)
    try:
        assert settings()['nice']==19
        for n,args in [('provenance',[base,prior]),('veto_probe',[base]),('reg_probe',[project,prior,scope/'synthetic'])]:
            target=here/(n+'.json')
            if target.is_file():continue
            guard.check()
            with (scope/(n+'.out')).open('w') as f, (scope/(n+'.err')).open('w') as err:
                proc=subprocess.Popen([sys.executable,'-I','-B',str(here/(n+'.py')),*map(str,args)],
                    stdout=f,stderr=err,start_new_session=True)
                while proc.poll() is None:
                    try:guard.check()
                    except Exception:
                        os.killpg(proc.pid,signal.SIGTERM)
                        proc.wait(timeout=5)
                        raise
                    time.sleep(.15)
                if proc.returncode:raise RuntimeError('fixture check failed: '+n)
            guard.check()
            result=json.loads((scope/(n+'.out')).read_text())
            target.write_text(json.dumps(result,indent=2))
    finally:guard.close()
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
