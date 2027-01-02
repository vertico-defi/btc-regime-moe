"""One private regression receipt. Native adapters dispatch only inside disposable tests."""
import json,os,subprocess,sys,time
from pathlib import Path
T=Path(__file__).resolve().parent;H=T.parent;I=H/'operations_20270102_endpoint'
GROUPS={'integration':['test_endpoints','test_controller','test_switch','test_integrated','test_admission','test_adapter','test_boundaries'],
        'recorder':['test_recorder','test_recovery'],'models':['test_forecast_worker'],'feed':['test_feeds']}
def run(group):
    import re
    tests=GROUPS[group]
    cmd=[sys.executable,'-IB','-c',"import sys,unittest;sys.path.insert(0,sys.argv.pop(1));unittest.main(module=None)",str(T if group=='feed' else I/'tests'),*tests]
    p=subprocess.run(cmd,capture_output=True,text=True,cwd=I,timeout=150)
    (T/'private'/('test-'+group+'.log')).write_text(p.stdout+p.stderr)
    print(p.stderr[-500:],flush=True)
    count=int(re.search(r'Ran (\d+) test',p.stderr)[1])
    if p.returncode:raise RuntimeError('failed '+group)
    out=T/'private'/('test-'+group+'.json');out.write_text(json.dumps(dict(passed=True,cases=count)))
if __name__=='__main__':
    os.umask(0o077)
    for x in sys.argv[1:]:run(x)
    if all((T/'private'/('test-'+x+'.json')).exists() for x in GROUPS):
        groups={x:json.loads((T/'private'/('test-'+x+'.json')).read_bytes()) for x in GROUPS}
        (T/'private/test-results.json').write_text(json.dumps(dict(passed=all(r['passed'] for r in groups.values()),groups=groups,
                total=sum(r['cases'] for r in groups.values()),native_unit_verification=True)))
