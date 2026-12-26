"""Independently recompute the bounded causal HMM histories from segment starts."""
import hashlib,json,os,time,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import hmm6a
ROOT=Path(__file__).resolve().parents[2];P=ROOT.parent/'gate_hierarchical_moe_phase5a_20261225T152253Z';CUTOFF=1767225600000

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
receipt=json.loads((ROOT/'receipts/HMM_PARENT_BINDINGS.json').read_text())
if receipt.get('status')!='pass_parent_hmm_clock_and_array_bindings':raise ValueError('HMM binding prerequisite')
source=P/'data/hmm_emissions.npz';clock=json.loads((P/'receipts/hmm_clock_join.json').read_text())
if sha(source)!=clock['output_sha256']:raise ValueError('emission commitment changed')
with np.load(source,allow_pickle=False) as z:t=z['timestamp'];raw=z['raw']
if t.shape!=(2040251,) or raw.shape!=(len(t),2) or np.any(t>=CUTOFF) or np.any(np.diff(t)<=0) or not np.isfinite(raw).all():raise ValueError('bounded emissions invalid')
checks=[]
for rec in receipt['folds']:
 fold=rec['fold'];n=rec['rows'];folder=P/'hmm'/f'fold{fold}';sel=json.loads((folder/'SELECTED.json').read_text());fit=raw[:rec['hmm_fit_rows']]
 if sha(folder/'selected.npz')!=rec['parameters_sha256'] or sha(folder/'filtered.npz')!=rec['filtered_sha256']:raise ValueError('HMM binding changed')
 with np.load(folder/'selected.npz',allow_pickle=False) as z:pi=z['pi'];T=z['P'];mu=z['mu'];var=z['var'];mean=z['mean'];std=z['std'];perm=z['permutation']
 if not np.array_equal(fit.mean(axis=0),mean) or not np.array_equal(fit.std(axis=0,ddof=0),std) or not np.array_equal(perm,np.asarray(sel['permutation'])):raise ValueError('HMM scaler or permutation mismatch')
 with np.load(folder/'filtered.npz',allow_pickle=False) as z:q=z['q'];reset=z['reset'];tt=z['timestamp']
 if not np.array_equal(tt,t[:n]) or not np.array_equal(reset,np.r_[True,np.diff(tt)!=60000]):raise ValueError('HMM reset mismatch')
 started=time.monotonic();reconstructed=hmm6a.forward(tt,(raw[:n]-mean)/std,mu,var,T,pi);err=float(np.max(abs(reconstructed-q)))
 if err>1e-10:raise ValueError('independent forward mismatch fold %d max %.17g'%(fold,err))
 checks.append({'fold':fold,'rows':n,'resets':int(reset.sum()),'max_absolute_difference':err,'elapsed_seconds':round(time.monotonic()-started,3)})
 print(json.dumps({'stage':'hmm_independent_forward','fold':fold,'rows':n,'max_error':err}),flush=True)
result={'status':'pass_independent_hmm_forward_and_scaler','source_bindings_sha256':sha(ROOT/'receipts/HMM_PARENT_BINDINGS.json'),'folds':checks,'algorithm':'independent log-domain recursion over full bounded segment histories','max_tolerance':1e-10};path=ROOT/'receipts/HMM_INDEPENDENT_FORWARD.json';fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
