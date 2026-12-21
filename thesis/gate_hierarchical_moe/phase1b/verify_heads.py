"""Reproduce saved E forecasts with trusted local A-head checkpoints."""
from pathlib import Path
import sys,json,numpy as np,pandas as pd,torch
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe';sys.path.insert(0,str(B));from phase1_models import Head
D=pd.read_csv(B/'data/phase0_corrected.csv');V=pd.read_csv(B/'data/features.csv');assert np.array_equal(D.decision_utc_ms,V.decision_utc_ms);t=D.decision_utc_ms.to_numpy('int64');torch.set_num_threads(1);out=[]
for fold in (1,2,3):
 for seed in (42,43,44):
  path=B/f'runs/phase1/fold{fold}_seed{seed}';pred=np.load(path/'predictions_e.npz');ix=np.searchsorted(t,pred['timestamp']);assert np.array_equal(t[ix],pred['timestamp']);cfg=json.loads((path/'transforms.json').read_text());T=V.trend.to_numpy()[ix];Z=V.z.to_numpy()[ix];raw=np.column_stack([V.log_vol.to_numpy()[ix],abs(T),abs(Z)]);cc=torch.tensor((raw-np.array(cfg['mean']))/np.array(cfg['std']),dtype=torch.float32);tt=torch.tensor(T[:,None],dtype=torch.float32);zz=torch.tensor(Z[:,None],dtype=torch.float32)
  for kind in ('breakout','trend','reversion'):
   m=Head(kind);o=torch.load(path/f'{kind}_best.pt',map_location='cpu',weights_only=False);m.load_state_dict(o['model']);m.eval()
   with torch.no_grad():value=torch.sigmoid(m(cc,tt,zz)).numpy().ravel()
   saved=pred['b'] if kind=='breakout' else pred['directions'][:,0 if kind=='trend' else 1];err=float(np.max(np.abs(value-saved)));assert err<=1e-7,(fold,seed,kind,err);out.append(dict(fold=fold,seed=seed,head=kind,rows=len(ix),maximum_absolute_difference=err))
  print('HEAD_REPRODUCTION',fold,seed,flush=True)
pd.DataFrame(out).to_csv(P/'results/head_reproduction.csv',index=False)
