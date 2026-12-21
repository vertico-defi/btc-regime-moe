"""Independent bounded sample of inherited A-fit first-hit labels."""
import json
from pathlib import Path
import numpy as np
from clock import make_parts,supervised_mask
from label_scan import first_hit
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';B=ROOT/'experiments/gate_hierarchical_moe_phase2_20261221T095433Z';BASE=1625097600000;STOP=1767225600000

def main():
 assert json.loads((P/'review/preflight.json').read_text())['status']=='pass'
 with np.load(B/'data/training_labels.npz',allow_pickle=False) as z:t=z['timestamp'];observed=z['label_observed'];outcome=z['outcome']
 split=json.loads((A/'split_manifest.json').read_text());rng=np.random.default_rng(20261219);grid=np.memmap(ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64',shape=((STOP-BASE)//100,));rows=[]
 for fold in (1,2,3):
  lo,hi=make_parts(split['folds'][fold-1])['A_fit'];pool=np.flatnonzero(supervised_mask(t,lo,hi));chosen=np.sort(rng.choice(pool,size=256,replace=False));censored=0
  for n in chosen:
   slot=(int(t[n])-BASE)//100;assert slot>=0 and slot+6002<=len(grid);scan=first_hit(grid[slot:slot+6002]);assert (scan is not None)==bool(observed[n]),(fold,int(t[n]))
   if scan is None:censored+=1
   else:assert scan==int(outcome[n]),(fold,int(t[n]))
  rows.append({'fold':fold,'sample_count':len(chosen),'censored':censored});print('LABEL_SAMPLE_VERIFIED',fold,len(chosen),flush=True)
 (P/'review/label_sample.json').write_text(json.dumps({'status':'pass','seed':20261219,'samples_by_fold':rows,'no_reserved_quotes':True},indent=2)+'\n')
if __name__=='__main__':main()
