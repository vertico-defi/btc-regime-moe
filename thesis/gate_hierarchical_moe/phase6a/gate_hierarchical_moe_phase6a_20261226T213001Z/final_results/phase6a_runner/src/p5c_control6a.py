"""Independently reproduce the Phase 5C 2025 paired Sharpe control."""
import hashlib,json,os
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];P=ROOT.parent/'gate_hierarchical_moe_phase5c_20261226T174325Z'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
science=json.loads((P/'SCIENCE_COMPLETE.json').read_text());folder=P/'numeric/canonical';commit=folder/'COMMIT.json';binding=folder/'binding.json';arrays=folder/'arrays.npz'
if sha(commit)!=science['evidence_sha256']['numeric/canonical/COMMIT.json']:raise ValueError('5C canonical science evidence')
rec=json.loads(commit.read_text())
if rec['binding_sha256']!=sha(binding) or rec['arrays_sha256']!=sha(arrays):raise ValueError('5C canonical commitments')
with np.load(arrays,allow_pickle=False) as z:d=z['daily']
if d.shape!=(1096,3,3) or d.dtype!=np.float64 or not np.isfinite(d).all():raise ValueError('invalid canonical axes')
def sharpe(x):
 sd=np.std(x,axis=1,ddof=1)
 with np.errstate(divide='ignore',invalid='ignore'):q=np.sqrt(365)*np.mean(x,axis=1)/sd
 return np.where((sd>0)&(np.ptp(x,axis=1)>0)&np.isfinite(q),q,np.nan)
point=sharpe(d[None,731:]);estimate=float(np.mean(point[0,:,2]-point[0,:,1]));rng=np.random.default_rng(20261219);draw=[]
for _ in range(50):
 blocks=[];offset=0
 for n in (365,366,365):
  L=7;starts=rng.integers(0,n-L+1,size=(100,(n+L-1)//L));blocks.append((starts[...,None]+np.arange(L)).reshape(100,-1)[:,:n]+offset);offset+=n
 ix=np.concatenate(blocks,axis=1)[:,731:];sh=sharpe(d[ix]);delta=sh[:,:,2]-sh[:,:,1]
 if not np.isfinite(delta).all():raise ValueError('undefined inherited bootstrap')
 draw.extend(np.mean(delta,axis=1))
interval=np.quantile(draw,[.025,.975]);reference=[-.5246215301670695,-1.1346199606947704,.034595613439569586];actual=[estimate,*interval.tolist()]
if not np.allclose(actual,reference,rtol=0,atol=1e-10):raise ValueError('5C positive control mismatch '+repr(actual))
out={'status':'pass_reproduced_5c_paired_sharpe','point':estimate,'lower':float(interval[0]),'upper':float(interval[1]),'draws':len(draw),'block_days':7,'seed':20261219,'tolerance':1e-10,'canonical_commit_sha256':sha(commit),'remaining':'Audit exact versus near-neutral scoring ties and threshold crossings using authenticated parent scoring masks.'};path=ROOT/'receipts/P5C_SHARPE_CONTROL.json';fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'w') as f:json.dump(out,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(out),flush=True)
