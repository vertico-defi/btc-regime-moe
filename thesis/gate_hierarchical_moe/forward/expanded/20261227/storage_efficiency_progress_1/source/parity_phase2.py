"""Bounded sampled Phase 2 candidate parity, including cutoff neighbors."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));from phase2 import Models;from frozen import Frozen
P=EX/'gate_hierarchical_moe_phase2_20261221T095433Z';A=EX/'gate_hierarchical_moe_phase4a_20261224T143203Z';SOURCE=P/'data/development_features.npz';STOP=1767225600000;ARMS=('T','M','F','K','A','N','A0','N0','U')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def call(b,p,cut):return 0 if b<cut else (1 if p>=.55 else -1 if p<=.45 else 0)
def main():
 model=Models();reference=Frozen(EX.parent)
 if sha(SOURCE)!='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff':raise ValueError('original feature source')
 with np.load(SOURCE,allow_pickle=False) as z:base={k:z[k] for k in ('timestamp','log_v','T','Z','J','R','I','D')}
 if np.any(base['timestamp']>=STOP) or np.any(np.diff(base['timestamp'])<=0):raise ValueError('reserved clock')
 design=readj(A/'DESIGN_FROZEN.json');check=readj(P/'review/E_stream_verification.json');records=[]
 for seed in (42,43,44):
  path=P/'data'/f'fold3_seed{seed}_streams.npz';evidence=[r for r in check['records'] if r['fold']==3 and r['seed']==seed]
  if len(evidence)!=1 or sha(path)!=evidence[0]['stream_sha256']:raise ValueError('Phase 2 stream provenance')
  with np.load(path,allow_pickle=False) as z:t=z['timestamp'];b=z['B'];saved={a:z['p_'+a] for a in ARMS}
  if len(t)!=522725 or np.any(t>=STOP):raise ValueError('stream bounds')
  cutoff=reference.head[seed][-1];indices=np.unique(np.r_[np.linspace(0,len(t)-1,96,dtype=int),*[np.argsort(abs(v-boundary))[:10] for v in saved.values() for boundary in (.45,.55)],np.argsort(abs(b-cutoff))[:10]])
  wanted=t[indices];feats=[]
  for month in range(1,13):
   key=f'2025-{month:02d}';f=A/'features'/f'{key}.npz'
   if sha(f)!=design['feature_months'][key]:raise ValueError('feature binding')
   with np.load(f,allow_pickle=False) as z:ts=z['selected_timestamp'];x=z['X_fold3']
   selected=wanted[(wanted>=ts[0])&(wanted<=ts[-1])];pos=np.searchsorted(ts,selected)
   if np.any(pos>=len(ts)) or not np.array_equal(ts[pos],selected):raise ValueError('feature join')
   feats.extend((int(ts[i]),x[i]) for i in pos)
  if len(feats)!=len(indices):raise ValueError('sample coverage')
  bp=np.searchsorted(base['timestamp'],wanted)
  if np.any(bp>=len(base['timestamp'])) or not np.array_equal(base['timestamp'][bp],wanted):raise ValueError('base clock')
  error=0.;eb=0.;mismatch=0
  for j,(_,x) in enumerate(feats):
   f={k:float(v[bp[j]]) for k,v in base.items() if k!='timestamp'};values=model.predict({'X0':x,'original':f},seed);bb,cut,_,_=reference.predict(f,seed);i=indices[j];eb=max(eb,abs(bb-float(b[i])))
   for arm in ARMS:
    value=values[arm];saved_p=float(saved[arm][i]);error=max(error,abs(value-saved_p));mismatch+=int(call(bb,value,cut)!=call(float(b[i]),saved_p,cut))
  if error>2e-16 or eb>1e-6 or mismatch:raise ValueError(f'Phase 2 source parity failed seed={seed} error={error:.18g} breakout={eb:.18g} mismatches={mismatch}')
  records.append({'seed':seed,'origins':len(indices),'max_abs_probability_error':error,'max_abs_breakout_error':eb,'call_mismatches':mismatch});print(json.dumps({'stage':'phase2_parity',**records[-1]}),flush=True)
 result={'status':'pass_sampled_phase2_parity','cells':records,'adapter_sha256':sha(HERE/'phase2.py'),'scope':'Bounded historical features, original Phase 2 precision tolerance and exact decisions; no outcomes.','limitations':['Live inputs, full account replay, historical full-clock equality and prospective execution remain unverified.']};p=ROOT/'receipts/PARTIAL_PHASE2_PARITY.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
