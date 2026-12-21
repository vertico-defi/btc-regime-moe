import sys,tempfile,json
from pathlib import Path
import pandas as pd,numpy as np,torch
from integration_training import run_fold
from simulator import replay
from decimal_midpoint import DecimalMidpoint
P=Path(__file__).resolve().parent;torch.set_num_threads(1)
def ms(s):return int(pd.Timestamp(s,tz='UTC').timestamp()*1000)
splits={'P':('2021-07-01','2022-01-01'),'A':('2022-01-01','2022-04-01'),'B':('2022-04-01','2022-05-01'),'C':('2022-05-01','2022-06-01'),'E':('2022-06-01','2022-06-02')};split={k:tuple(map(ms,v)) for k,v in splits.items()}
f=pd.read_csv(P/'data/phase0_corrected.csv');v=pd.read_csv(P/'data/features.csv');assert np.array_equal(f.decision_utc_ms,v.decision_utc_ms);keep=f.decision_utc_ms<split['E'][1];f=f.loc[keep].reset_index(drop=True);v=v.loc[keep].reset_index(drop=True);t=v.trend.to_numpy();z=v.z.to_numpy();c=np.column_stack([v.log_vol.to_numpy(),abs(t),abs(z)])
with tempfile.TemporaryDirectory(dir=P/'runs') as d:
 try:run_fold(f,c,t,z,split,42,d+'/a',epochs=1,interrupt_after_checkpoint=True)
 except InterruptedError:pass
 else:raise AssertionError('no interruption')
 run_fold(f,c,t,z,split,42,d+'/a',epochs=1);run_fold(f,c,t,z,split,42,d+'/b',epochs=1)
 a=np.load(d+'/a/predictions_e.npz');b=np.load(d+'/b/predictions_e.npz');assert all(np.array_equal(a[k],b[k]) for k in a.files);assert open(d+'/a/transforms.json').read()==open(d+'/b/transforms.json').read()
 for name in ('breakout','trend','reversion','free','gate_constant','gate_affine','gate_nonlinear'):
  x=torch.load(d+'/a/'+name+'_best.pt',weights_only=False);y=torch.load(d+'/b/'+name+'_best.pt',weights_only=False);assert x['epoch']==y['epoch'] and all(torch.equal(x['model'][k],y['model'][k]) for k in x['model'])
 prices=np.memmap(P/'../../studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64');base=1625097600000;lo,hi=split['E'];i=(lo-base)//100;j=(hi-base)//100;exact=DecimalMidpoint()
 cutoff=json.loads(open(d+'/a/transforms.json').read())['training_hit_prevalence']
 def replay_npz(x):
  decisions={int(t//100):(float(v),float(w)) for t,v,w in zip(x['timestamp'],x['b'],x['directions'][:,5])}
  return replay(prices[i:j],decisions,cutoff,start_slot=lo//100,end_boundary_price=float(prices[j]),decimal_direction=exact.direction,grid_origin_ms=0)
 ra,rb=replay_npz(a),replay_npz(b);assert ra==rb and ra['complete'];print('PASS REAL interrupted/resumed selected checkpoints predictions scalers actions equity metrics match')
