"""Non-deploying fault and receipt checks for the exact proposed gates."""
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import contextlib,json,os,sys,tempfile,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,BASE,MIB,encoded,require,sha,write_new,paths
paths()
from guard import validate_plan,QUAL_CAP,PUBLIC_CAP,PUBLIC_START
from host_health import Health
def reject(f):
    try:f()
    except (ValueError,OSError) as exc:return str(exc)
    raise AssertionError('unsafe condition accepted')
def plan_cases(tmp):
    (tmp/'private').mkdir()
    (tmp/'bound.py').write_bytes(b'print(1)\n')
    doc=dict(sources={'bound.py':sha(tmp/'bound.py')},public_start_ms=PUBLIC_START,separate_budget_bytes=PUBLIC_CAP)
    p=tmp/'proposal.json';write_new(p,doc);digest=sha(p)
    consent=tmp/'private/live-approval.json'
    with patch('guard.HERE',tmp),patch('guard.time.time_ns',return_value=(PUBLIC_START-55000)*10**6):
        reject(lambda:validate_plan(digest,consent))
        write_new(consent,dict(plan_sha256=digest,action='one 24-hour public-input forecast comparison',utc_start_ms=PUBLIC_START,attempts=1))
        consent.chmod(0o600);require(validate_plan(digest,consent)==doc,'valid synthetic grant refused')
        reject(lambda:validate_plan('0'*64,consent))
        consent.chmod(0o644);reject(lambda:validate_plan(digest,consent));consent.chmod(0o600)
        with patch('guard.time.time_ns',return_value=(PUBLIC_START+1)*10**6):reject(lambda:validate_plan(digest,consent))
        (tmp/'bound.py').write_bytes(b'changed\n');reject(lambda:validate_plan(digest,consent))
def host_cases(tmp):
    panel=tmp/'panel';minimum=10**9
    for reason in ('disk','memory','io','heartbeat','production_risk','swap','clock'):
        host=object.__new__(Health);host.root=tmp;host.pid=123;host.panel=panel
        host.last_swap=[1,1];host.offset=time.time()-time.monotonic();host.minimum=minimum;host.budget_root=None
        p=dict(running=True,writer_pid=123,last_slot_ms=int(time.time()*1000),faulted=False,
               risk=dict(alerts=[],draining=False,updated_monotonic=time.monotonic()),cohorts={'five':{'accounts':5}})
        if reason=='heartbeat':p['last_slot_ms']-=10000
        if reason=='production_risk':p['risk']['draining']=True
        if reason=='clock':host.offset-=1
        panel.write_bytes(encoded(p))
        pressure=lambda k: [5,1] if reason=='memory' and k=='memory' else [20,5] if reason=='io' and k=='io' else [0,0]
        counters=lambda path,names: [4*1024**2] if names==['MemAvailable'] else ([2,1] if reason=='swap' else [1,1])
        with patch('host_health.pressure',side_effect=pressure),patch('host_health.values',side_effect=counters),patch('host_health.shutil.disk_usage',return_value=SimpleNamespace(free=minimum-1 if reason=='disk' else minimum)):
            require(host.read()['alerts']==[reason],'guard classification '+reason)
def main():
    from analysis import full,prefix
    from transport import Source
    from guard import CombinedHealth
    from boundary_tests import guards
    with tempfile.TemporaryDirectory(dir=HERE/'private') as path:
        plan_cases(Path(path));host_cases(Path(path))
    class Failed:
        def send(self,*a):raise BlockingIOError
    s=Source(Failed(),0);reject(lambda:s.append('invalidate',0));require(s.failed,'source loss was not latched')
    q=max((HERE/'private').glob('qualification-*/qualification.json'));work=q.parent
    # Verify both readback of an existing result and clean atomic creation on
    # a new, private hardlinked, byte-identical fixture. No experiment rerun.
    before={n:sha(work/'accelerated'/n) for n in ('analysis.json','origin-results.sqlite3')}
    v=full(work/'accelerated')
    with tempfile.TemporaryDirectory(dir=HERE/'private') as tmp:
        tmp=Path(tmp);src=work/'accelerated'
        for f in src.rglob('*'):
            rel=f.relative_to(src)
            if f.is_dir():(tmp/rel).mkdir(exist_ok=True)
            elif f.name not in ('analysis.json','origin-results.sqlite3','writer.lock'):os.link(f,tmp/rel)
        require(full(tmp)==v and full(tmp)==v,'derived audit not atomic or idempotent')
    require(before=={n:sha(work/'accelerated'/n) for n in before},'audit modified original')
    result=dict(original_guards=['disk','memory','io','heartbeat','production_risk','swap','clock'],source_failure_latched=True,
                bad_digest_rejected=True,private_grant_required=True,window_enforced=True,source_tamper_rejected=True,
                fresh_derived_audit=True,idempotent_derived_audit=True)
    write_new(HERE/'private'/f'boundary-receipt-{time.time_ns()}.json',result);print(json.dumps(result))
if __name__=='__main__':main()
