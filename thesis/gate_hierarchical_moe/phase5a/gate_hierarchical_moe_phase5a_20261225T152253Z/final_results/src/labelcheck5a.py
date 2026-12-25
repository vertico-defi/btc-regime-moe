"""Independent 256-origin per fold bounded training label verification."""
import json,sys
from datetime import datetime
import numpy as np
from preflight5a import sha

def ms(s):return int(datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()*1000)
def first_hit(prices,t,decimal):
 p=np.asarray(prices,dtype=np.float64)
 if p.shape!=(6002,) or not np.isfinite(p[1]) or p[1]<=0:return None
 a=float(p[1]);upper=a*1.005;lower=a*.995
 for i in range(2,6002):
  x=float(p[i])
  if not np.isfinite(x) or x<=0:return None
  tol=8*np.finfo(float).eps*max(a,x)
  direction=decimal.direction(int(t+100),int(t+i*100)) if abs(x-upper)<=tol or abs(x-lower)<=tol else int(x>upper)-int(x<lower)
  if direction:return 1 if direction>0 else 2
 return 0

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('label audit requires resource guard')
 base=root.parent;p4b=base/'gate_hierarchical_moe_phase4b_20261225T084552Z';p4a=base/'gate_hierarchical_moe_phase4a_20261224T143203Z';src=p4b/'phase4b_runner/src'
 receipt=json.loads((root/'receipts/hmm_clock_join.json').read_text());data=root/'data/hmm_emissions.npz'
 if sha(data)!=receipt['output_sha256']:raise ValueError('HMM clock changed')
 with np.load(data,allow_pickle=False) as z:clock=z['timestamp']
 split=base/'gate_hierarchical_moe/split_manifest.json'
 if sha(split)!='cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f':raise ValueError('split changed')
 folds=json.loads(split.read_text())['folds'];rng=np.random.default_rng(20261219);results=[]
 sys.path.insert(0,str(src))
 try:
  import context4b
  parent=context4b.Parent(root,ctx.guard);sys.path.insert(0,str(parent.src))
  try:
   import grid4a,decimal4a
   for n in ('grid4a','decimal4a'):
    if sha(parent.src/(n+'.py'))!=parent.manifest['src/'+n+'.py']:raise ValueError('parent audit source changed '+n)
   grid=grid4a.Grid();decimal=decimal4a.DecimalMidpoint()
   for fold in (1,2,3):
    if ctx.guard() is not True:raise RuntimeError('guard lost')
    f=folds[fold-1];e_start=ms(f['E'][0]);lo=ms(f['A'][0]);t=clock[clock<e_start]
    lab=parent.labels(t,lo,e_start,e_start);t=lab['timestamp'];observed=lab['observed'];outcome=lab['outcome'];allowed=np.zeros(len(t),bool)
    for name in ('A','B'):
     a,b=map(ms,f[name]);cut=a+(b-a)*85//100
     for left,right in ((a,cut),(cut,b)):allowed|=(t>=left)&(t+600200<right)
    pool=np.flatnonzero(allowed)
    if len(pool)<256:raise ValueError('insufficient bounded audit origins')
    groups=[pool[observed[pool]&(outcome[pool]==v)] for v in (0,1,2)]+[pool[~observed[pool]]];chosen=[]
    for group in groups:
     if len(group):chosen.extend(rng.choice(group,size=min(48,len(group)),replace=False).tolist())
    chosen=set(chosen);remaining=np.array([i for i in pool if int(i) not in chosen],dtype=np.int64)
    if len(chosen)<256:chosen.update(rng.choice(remaining,size=256-len(chosen),replace=False).tolist())
    counts={'upper':0,'lower':0,'neither':0,'censored':0}
    for i in sorted(chosen):
     if ctx.guard() is not True:raise RuntimeError('guard lost')
     origin=int(t[i]);answer=first_hit(grid.read(origin,origin+600200),origin,decimal)
     if (answer is not None)!=bool(observed[i]) or (answer is not None and answer!=int(outcome[i])):raise ValueError('training label mismatch fold '+str(fold)+' origin '+str(origin))
     counts['censored' if answer is None else ('neither','upper','lower')[answer]]+=1
    results.append({'fold':fold,'checked':len(chosen),'categories':counts,'prefix_sha256':lab['prefix_sha256'],'prefix_bytes':lab['prefix_bytes']});print(json.dumps({'stage':'training_label_audit','fold':fold,'checked':len(chosen)}),flush=True)
  finally:sys.path.remove(str(parent.src))
 finally:sys.path.remove(str(src))
 result={'status':'pass_training_label_audit','records':results,'clock_sha256':receipt['output_sha256'],'evaluation_outcomes_accessed':False}
 (root/'receipts/training_label_audit.json').write_text(json.dumps(result,sort_keys=True)+'\n')
