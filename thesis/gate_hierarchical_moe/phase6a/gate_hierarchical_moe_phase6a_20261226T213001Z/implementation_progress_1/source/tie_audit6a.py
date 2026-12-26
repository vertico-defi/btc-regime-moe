"""Audit the pre-existing 5C tie discrepancy, without producing 6A training inputs."""
import hashlib,importlib,json,os,sys
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));import guard_identity6a as auth
if not auth.guarded():raise RuntimeError('verified resource guard required')
EX=ROOT.parent;P=EX/'gate_hierarchical_moe_phase4b_20261225T084552Z';B=EX/'gate_hierarchical_moe_phase5b_20261226T110718Z';C=EX/'gate_hierarchical_moe_phase5c_20261226T174325Z';src=P/'phase4b_runner/src'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(1048576),b''):h.update(x)
 return h.hexdigest()
m=json.loads((P/'CODE_MANIFEST.json').read_text())
if sha(P/'CODE_MANIFEST.json')!='db493291dd23caa784bcf070025fd2c9999c3c34a350719d78efd521abcec5b5':raise ValueError('4B manifest')
names=('context4b','gate_bridge','input_bridge','kernels4b','cross_keys','replay_bridge')
for name in names:
 if sha(src/(name+'.py'))!=m['src/'+name+'.py']:raise ValueError('4B source '+name)
sys.path.insert(0,str(src));context=importlib.import_module('context4b')
for name in names:
 module=sys.modules.get(name)
 if module is not None and Path(module.__file__).resolve()!=src/(name+'.py'):raise ValueError('foreign upstream import')
parent=context.Parent(ROOT,auth.guarded);science=json.loads((C/'SCIENCE_COMPLETE.json').read_text());sr=C/'receipts/SCORING_VERIFIED.json'
if sha(sr)!=science['evidence_sha256']['receipts/SCORING_VERIFIED.json']:raise ValueError('5C scoring receipt')
scoring=json.loads(sr.read_text());weights_folder=B/'models/fold3/K6';wcommit=json.loads((weights_folder/'COMMIT.json').read_text())
if sha(weights_folder/'payload.json')!=wcommit['payload_sha256'] or sha(weights_folder/'binding.json')!=wcommit['binding_sha256']:raise ValueError('K6 weight commitment')
w=np.asarray(json.loads((weights_folder/'payload.json').read_text())['weights'],dtype=np.float64)
lo=int(datetime(2025,1,1,tzinfo=timezone.utc).timestamp()*1000);end=1767225600000;records=[];labels=None
for seed in (42,43,44):
 if not auth.guarded():raise RuntimeError('lost resource guard')
 folder=B/'forecasts'/f'fold3_e{seed}';commit=json.loads((folder/'COMMIT.json').read_text());path=folder/'arrays.npz'
 if commit['arrays_sha256']!=sha(path) or commit['binding_sha256']!=sha(folder/'binding.json'):raise ValueError('forecast commitment')
 with np.load(path,allow_pickle=False) as z:t=z['timestamp'];f=z['experts'];b=z['breakout'];old=z['policies'][:,10]
 if np.any(t>=end) or np.any(np.diff(t)<=0):raise ValueError('evaluation clock')
 k=np.sum(f*w,axis=1);k[np.all(f==.5,axis=1)]=.5
 if not np.array_equal(k,old):raise ValueError('K6 reconstruction')
 nf=f.copy();nf[:,4]=.5;n=np.sum(nf*w,axis=1);n[np.all(nf==.5,axis=1)]=.5;e=f[:,0]
 if labels is None:
  labels=parent.labels(t,lo,end,end);ts=labels['timestamp'];pos=np.searchsorted(t,ts)
  if not np.array_equal(ts,t[t+600200<end]) or not np.array_equal(t[pos],ts):raise ValueError('5C scoring clock')
 mask=labels['observed']&np.isin(labels['outcome'],[1,2])&(b[pos]>=.2);a=e[pos][mask];q=n[pos][mask];ref=next(x for x in scoring['cells'] if x['fold']==3 and x['seed']==seed)
 if len(a)!=ref['screened_hits']:raise ValueError('5C hit denominator')
 e_ties=int(np.count_nonzero(a==.5));n_ties=int(np.count_nonzero(q==.5));bins={x['policy']:x for x in ref['reliability']}
 if e_ties!=bins['E1']['ties'] or n_ties!=bins['K6N']['ties']:raise ValueError('5C exact tie mismatch')
 crossing=lambda p:np.where(p>=.55,1,np.where(p<=.45,-1,0))
 records.append({'seed':seed,'screened_hits':len(a),'E1_exact_ties':e_ties,'K6N_exact_ties':n_ties,'E1_near_ties_1e-12':int(np.count_nonzero(abs(a-.5)<=1e-12)),'K6N_near_ties_1e-12':int(np.count_nonzero(abs(q-.5)<=1e-12)),'exact_tie_membership_disagreement':int(np.count_nonzero((a==.5)!=(q==.5))),'call_boundary_disagreement':int(np.count_nonzero(crossing(a)!=crossing(q)))})
 print(json.dumps({'stage':'5c_tie_audit','seed':seed,'denominator':len(a)}),flush=True)
parent._label_unchanged();out={'status':'pass_parent_5c_scoring_tie_audit','scope':'existing 5C post-lock diagnostic only; not a 6A training input','records':records,'scoring_receipt_sha256':sha(sr)};path=ROOT/'receipts/P5C_TIE_AUDIT.json';fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'w') as f:json.dump(out,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(out),flush=True)
