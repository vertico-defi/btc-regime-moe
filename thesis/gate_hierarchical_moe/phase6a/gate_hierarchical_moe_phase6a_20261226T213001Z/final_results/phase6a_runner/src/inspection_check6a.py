"""Independently verify preliminary actual-shell inspection outputs."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));import core6a,guard_identity6a
if not guard_identity6a.guarded():raise RuntimeError('verified resource guard required')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read_log(path):
 s=path.read_text();i=s.find('{')
 if i<0:raise ValueError('inspection output missing')
 return json.JSONDecoder().raw_decode(s[i:])[0]
fixture=ROOT/'tmp/synthetic_inspection/case.json';stored=json.loads(fixture.read_text());marker=json.loads((fixture.parent/'COMMIT.json').read_text())
if marker['sha256']!=sha(fixture) or stored['scope']!='synthetic_only':raise ValueError('fixture commitment')
x=np.asarray([r['signal'] for r in stored['rows']]);q=np.asarray([r['state_probability'] for r in stored['rows']]);g=np.ones((6,6))*2;g[:,1]=0;_,p=core6a.predict(x,q,g);_,base=core6a.global_heads(x,np.ones(6),np.ones(6))
for i,r in enumerate(stored['rows']):
 if r['P_probability']!=float(p[i]) or r['G_probability']!=float(base[i]):raise ValueError('synthetic prediction disagreement')
checks={}
for name,event in (('changed','changed-call'),('veto','veto'),('blocked','blocked'),('timestamp',None),('nomatch','timeout')):
 path=ROOT/'logs'/f'preliminary_synthetic_{name}.log';out=read_log(path);expected=[r for r in stored['rows'] if (r['timestamp_ms']==1704067260000 if name=='timestamp' else event in r['events'])]
 if out.get('scope')!='synthetic_only' or out.get('rows')!=expected or out.get('count')!=len(expected) or out.get('module_origin')!=str((HERE/'inspect6a.py').resolve()):raise ValueError('shell fixture mismatch '+name)
 checks[name]={'count':len(expected),'output_sha256':sha(path)}
log=ROOT/'logs/preliminary_reference_inspection.log';out=read_log(log)
if out.get('scope')!='authenticated_parent_F6_reference' or out.get('count')!=1:raise ValueError('F6 reference inspection')
r=out['rows'][0];P=ROOT.parent/'gate_hierarchical_moe_phase5b_20261226T110718Z';folder=P/'forecasts/fold2_e42';commit=json.loads((folder/'COMMIT.json').read_text())
if sha(folder/'arrays.npz')!=commit['arrays_sha256'] or sha(folder/'binding.json')!=commit['binding_sha256']:raise ValueError('forecast commitment')
with np.load(folder/'arrays.npz',allow_pickle=False) as z:
 t=z['timestamp'];i=int(np.searchsorted(t,r['timestamp_ms']))
 if i>=len(t) or t[i]!=r['timestamp_ms'] or r['breakout']!=float(z['breakout'][i]) or r['direction_probability']!=float(z['policies'][i,8]) or r['signals']!=z['signals'][i].tolist() or r['expert_probabilities']!=z['experts'][i].tolist():raise ValueError('reference forecast mismatch')
folder=P/'accounts/fold2_e42_F6_p20';commit=json.loads((folder/'COMMIT.json').read_text())
if sha(folder/'arrays.npz')!=commit['arrays_sha256'] or sha(folder/'binding.json')!=commit['binding_sha256']:raise ValueError('account commitment')
with np.load(folder/'arrays.npz',allow_pickle=False) as z:
 if r['raw_call']!=int(z['calls'][i]) or r['available']!=bool(z['available'][i]) or r['equity']!=float(z['equity'][i]):raise ValueError('reference account mismatch')
if 'reserved 2026 timestamp is forbidden' not in (ROOT/'logs/preliminary_reserved_rejection.log').read_text():raise ValueError('reserved timestamp not rejected')
print(json.dumps({'status':'pass_preliminary_shell_inspection','synthetic_cases':checks,'parent_reference':'verified','reserved_timestamp':'rejected','scope':'preliminary only; rerun source-bound checks after implementation is complete'}),flush=True)
