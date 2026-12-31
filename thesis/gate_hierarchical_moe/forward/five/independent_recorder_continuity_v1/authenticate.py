"""Bind the retained trial to the reviewed artifacts on both sides of the production switch."""
from pathlib import Path
import hashlib,json,subprocess,sys
out=Path(__file__).resolve().parent
base=out.parent
project=base.parents[1]
old=base/'recorder_recovery_20261230T202604Z'
deploy=base/'diagnostics_deployment_20261231T102656Z'
co=base/'publication-checkout'
def blob(commit,sub,name):
    return subprocess.check_output(['git','-C',str(co),'show',commit+':thesis/gate_hierarchical_moe/forward/five/'+sub+'/'+name])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
prior='f652c0a437b7ddbb145681091f0236ca25c9e634'
s=json.loads(blob(prior,'recorder_recovery_trial_v1','checksums.json'))
assert all(sha(old/n)==h for n,h in s.items())
tests=blob(prior,'recorder_recovery_trial_v1','test-results.json')
assert tests==(old/'test-results.json').read_bytes()
v=json.loads(blob('0de1c666012e12425a3318e53b088e44aa147cb0','recorder_qualification_v1','versions.json'))
p=base/'guard_repair_20261231T093610Z/proposal.json'
assert sha(p)=='1731503cbe8144c0170a3bb1365b482149b9f12af23bf4eb1610ee8ec877198d'
rel=json.loads(p.read_bytes())['release']
sys.path[:0]=[str(base/'amendment'),str(old)]
from release_pair import fingerprint
from verify import settings
assert fingerprint(base/'host')==rel['review_tree'] and fingerprint(deploy/'candidate-host')==rel['predecessor_tree']
changed=[]
for n,h in v['source_sha256'].items():
    path=project/n
    if sha(path)!=h:
        assert path.parent==base/'host' and sha(deploy/'candidate-host'/path.name)==h and sha(path)==rel['files'][path.name]
        changed.append(path.name)
assert sorted(changed)==['cold_start.py','cutover.py','successor.py']
assert sha(Path(sys.executable))==v['executable_sha256']
params=json.loads((base/'proposal-ecc3230f0e6c43338b0b270e5cbbe504.json').read_bytes())['frozen_parameters']
m={str(Path(k).relative_to(project)):h for k,h in params.items()}
assert hashlib.sha256(json.dumps(m,sort_keys=True,separators=(',',':')).encode()).hexdigest()==v['frozen_relative_manifest_sha256']
assert all(sha(Path(n))==h for n,h in params.items())
print(json.dumps(dict(recorder_files=len(s),sources=len(v['source_sha256']),parameters=len(params),authorized_host_differences=sorted(changed),retained_test_receipt=True,runtime=settings())))
