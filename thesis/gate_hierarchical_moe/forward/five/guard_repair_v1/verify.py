from pathlib import Path
import hashlib,json,sys
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D))
from plan_review import main
main(Path(sys.argv[1]).resolve())
p=D/'private'
assert 'Ran 16 tests' in (p/'regress.log').read_text() and (p/'regress.log').read_text().strip().endswith('OK')
for r in p.glob('test-health-*.jsonl'):
    assert all(not json.loads(l)['alerts'] for l in r.read_text().splitlines())
print('Supplied 16-test result and retained health samples verified.')
import subprocess
base=Path(sys.argv[1]).resolve();co=base/'publication-checkout';prefix='thesis/gate_hierarchical_moe/forward/five/'
def blob(commit,sub,file):
    return subprocess.check_output(['git','-C',str(co),'show',commit+':'+prefix+sub+'/'+file])
sub='bounded_swap_rehearsal_v1';commit='7e2b62c7db0aadf80b0a6e8e8c23a5dbadc375f5'
for name in ('test_veto.py','veto.py','release_pair.py'):
    seal=json.loads(blob(commit,sub,'EXPORT_MANIFEST.json'))['files'][name]
    assert hashlib.sha256((base/'amendment'/name).read_bytes()).hexdigest()==seal['source_sha256']
    assert hashlib.sha256(blob(commit,sub,name)).hexdigest()==seal['export_sha256']
health=next(base.glob('recorder_recovery_*'))/'host_health.py'
assert health.read_bytes()==blob('f652c0a437b7ddbb145681091f0236ca25c9e634','recorder_recovery_trial_v1','host_health.py')
print('Retained fixture source and production health watcher match their pinned publications.')
