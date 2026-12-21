"""Join saved phase1 outcomes to original prediction timestamps; no fitting."""
from pathlib import Path
import json,sys
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe';d=pd.read_csv(B/'data/phase0_corrected.csv');t=d.decision_utc_ms.to_numpy('int64');assert np.all(np.diff(t)==60000);splits=json.loads((B/'split_manifest.json').read_text());out=P/'results/outcomes';out.mkdir(exist_ok=True)
for fold in splits['folds']:
 f=fold['fold'];start,end=[int(pd.Timestamp(s).timestamp()*1000) for s in fold['E']]
 for seed in (42,43,44):
  z=np.load(B/f'runs/phase1/fold{f}_seed{seed}/predictions_e.npz');ts=z['timestamp'];ix=np.searchsorted(t,ts);assert np.array_equal(t[ix],ts);q=d.iloc[ix];assert q.eligible_at_t.eq(1).all();assert (ts>=start).all() and (ts<end).all();np.savez_compressed(out/f'fold{f}_seed{seed}.npz',timestamp=ts,outcome=q.outcome.to_numpy('int8'),label_observed=q.label_observed.to_numpy('bool'),hit_utc_ms=q.hit_utc_ms.to_numpy('int64'),anchor_observed=q.anchor_observed.to_numpy('bool'),strict_bounded=(ts+600200<end));print('OUTCOMES',f,seed,len(ts),'observed',int(q.label_observed.sum()),'bounded',int((ts+600200<end).sum()),flush=True)
