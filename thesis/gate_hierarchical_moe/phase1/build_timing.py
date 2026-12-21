"""Persist integer UTC timing and per-fold next chronological boundary."""
from pathlib import Path
import json,os
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent;x=pd.read_csv(P/'data/phase0_corrected.csv',usecols=['decision_utc_ms','eligible_at_t']);t=x.decision_utc_ms.to_numpy('int64');d={'latest_feature_ms':t,'decision_ms':t,'anchor_ms':t+100,'horizon_end_ms':t+600100,'possible_exit_ms':t+600200,'eligible_at_t':x.eligible_at_t.to_numpy('bool')};spec=json.loads((P/'split_manifest.json').read_text())
def m(s):return int(pd.Timestamp(s).timestamp()*1000)
for fold in spec['folds']:
 next_bound=np.full(len(t),-1,dtype='int64');name=np.zeros(len(t),dtype='int8')
 for b,k in enumerate(('A','B','C','E'),1):
  a,z=map(m,fold[k]);use=(t>=a)&(t<z);next_bound[use]=z;name[use]=b
  if k in ('A','B'):
   cut=a+int((z-a)*.85);next_bound[use&(t<cut)]=cut
 d[f'fold{fold["fold"]}_block']=name;d[f'fold{fold["fold"]}_next_boundary_ms']=next_bound;d[f'fold{fold["fold"]}_supervised_before_boundary']=(next_bound>=0)&(t+600200<next_bound)
target=P/'data/decision_timing.npz';tmp=P/'data/decision_timing.tmp.npz';np.savez_compressed(tmp,**d);os.replace(tmp,target);print('TIMING_COMPLETE',len(t),flush=True)
