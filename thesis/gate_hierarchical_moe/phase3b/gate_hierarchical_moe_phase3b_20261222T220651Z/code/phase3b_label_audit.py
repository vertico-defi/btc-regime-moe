"""Bounded, stratified, independent scan of authenticated A/B labels."""
import json,os
from pathlib import Path
import numpy as np
from clock import make_parts,supervised_mask
from phase3b_grid import resolver
from label_scan import first_hit
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';B=ROOT/'experiments/gate_hierarchical_moe_phase2_20261221T095433Z';BASE=1625097600000;STOP=1767225600000

def main():
 if json.loads((P/'review/preflight.json').read_text())['status']!='pass':raise ValueError('preflight required')
 with np.load(B/'data/training_labels.npz',allow_pickle=False) as z:t=z['timestamp'];observed=z['label_observed'];outcome=z['outcome']
 split=json.loads((A/'split_manifest.json').read_text());rng=np.random.default_rng(20261219);grid=np.memmap(ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64',shape=((STOP-BASE)//100,));exact=resolver();records=[]
 for fold in (1,2,3):
  parts=make_parts(split['folds'][fold-1]);all_rows=[]
  for part in ('A_fit','A_validation','B_fit','B_validation'):
   idx=np.flatnonzero(supervised_mask(t,*parts[part]));obs=observed[idx];y=outcome[idx];categories=[idx[obs&(y==k)] for k in (0,1,2)]+[idx[~obs]];selected=[]
   for pool in categories:
    n=min(16,len(pool));selected.extend(rng.choice(pool,size=n,replace=False).tolist())
   remaining=np.setdiff1d(idx,np.asarray(selected,dtype=int),assume_unique=False);selected.extend(rng.choice(remaining,size=64-len(selected),replace=False).tolist());chosen=np.sort(np.asarray(selected,dtype=np.int64));assert len(np.unique(chosen))==64
   counts={'fold':fold,'part':part,'samples':64,'upper':0,'lower':0,'neither':0,'censored':0,'decimal_resolutions':0}
   for n in chosen:
    slot=(int(t[n])-BASE)//100
    if slot<0 or slot+6002>len(grid) or int(t[n])+600200>=parts[part][1]:raise ValueError('audit sample exceeds allowed part')
    arr=grid[slot:slot+6002]
    try:out=first_hit(arr)
    except ArithmeticError:
     anchor=float(arr[1]);out=0
     if not np.isfinite(anchor) or anchor<=0:out=None
     else:
      for j in range(2,6002):
       v=float(arr[j])
       if not np.isfinite(v) or v<=0:out=None;break
       if min(abs(v-1.005*anchor),abs(v-.995*anchor))<=1e-10*max(1.,abs(anchor)):
        side=exact((slot+1)*100+BASE,(slot+j)*100+BASE);counts['decimal_resolutions']+=1
        if side:out=1 if side>0 else 2;break
       elif v>=1.005*anchor:out=1;break
       elif v<=.995*anchor:out=2;break
    if (out is not None)!=bool(observed[n]) or (out is not None and out!=int(outcome[n])):raise ValueError(f'label mismatch fold={fold} part={part} timestamp={int(t[n])}')
    counts['censored' if out is None else {0:'neither',1:'upper',2:'lower'}[out]]+=1
   all_rows.append(counts)
  records.extend(all_rows);print('PHASE3B_LABEL_AUDIT_PASS',fold,256,flush=True)
 out={'status':'pass','seed':20261219,'selection':'64 per A-fit, A-validation, B-fit and B-validation; outcome/censoring strata with deterministic fill','samples_per_fold':256,'parts':records,'no_reserved_quotes':True};target=P/'review/label_audit.json';tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(out,indent=2)+'\n');os.replace(tmp,target)
if __name__=='__main__':main()
