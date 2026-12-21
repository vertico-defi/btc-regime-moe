"""Sample A-fit labels by an independent bounded first-hit scan."""
import hashlib,json
from pathlib import Path
import numpy as np
from clock import make_parts,supervised_mask
from label_scan import first_hit
from verify_clocks import A,BASE,STOP
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1]
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 p=P/'data/training_labels.npz';meta=json.loads((P/'review/training_labels_preparation.json').read_text());assert sha(p)==meta['sha256']
 with np.load(p,allow_pickle=False) as z:t=z['timestamp'];observed=z['label_observed'];outcome=z['outcome']
 split=json.loads((A/'split_manifest.json').read_text());rng=np.random.default_rng(20261219);grid=np.memmap(ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64',shape=((STOP-BASE)//100,));rows=[]
 for fold in (1,2,3):
  lo,hi=make_parts(split['folds'][fold-1])['A_fit'];pool=np.flatnonzero(supervised_mask(t,lo,hi));chosen=np.sort(rng.choice(pool,size=256,replace=False));censored=0
  for n in chosen:
   slot=(int(t[n])-BASE)//100;assert slot>=0 and slot+6002<=len(grid);scan=first_hit(grid[slot:slot+6002]);assert (scan is not None)==bool(observed[n]),(fold,int(t[n]),scan,bool(observed[n]))
   if scan is None:censored+=1
   else:assert scan==int(outcome[n]),(fold,int(t[n]),scan,int(outcome[n]))
  rows.append({'fold':fold,'sample_count':len(chosen),'censored':censored,'first_ms':int(t[chosen[0]]),'last_ms':int(t[chosen[-1]])});print('TRAIN_LABEL_SAMPLE_VERIFIED',fold,len(chosen),flush=True)
 (P/'review/training_label_scan.json').write_text(json.dumps({'status':'pass','sampling_seed':20261219,'samples_by_fold':rows,'horizon_ticks':6000,'no_2026_quotes':True},indent=2)+'\n')
if __name__=='__main__':main()
