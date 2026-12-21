"""Bounded real-data pilot; never a production result."""
from pathlib import Path
import json,sys,time
import numpy as np,pandas as pd,torch
from integration_training import run_fold
from simulator import replay
from decimal_midpoint import DecimalMidpoint
from evaluation import class_metrics
P=Path(__file__).resolve().parent

def ms(s):return int(pd.Timestamp(s,tz='UTC').timestamp()*1000)
def main():
 torch.set_num_threads(1);now=time.time()
 splits={'P':('2021-07-01','2022-01-01'),'A':('2022-01-01','2022-04-01'),'B':('2022-04-01','2022-05-01'),'C':('2022-05-01','2022-06-01'),'E':('2022-06-01','2022-06-08')};split={k:tuple(map(ms,v)) for k,v in splits.items()}
 frame=pd.read_csv(P/'data/phase0_corrected.csv');features=pd.read_csv(P/'data/features.csv');assert np.array_equal(frame.decision_utc_ms,features.decision_utc_ms)
 take=frame.decision_utc_ms<split['E'][1];frame=frame.loc[take].reset_index(drop=True);features=features.loc[take].reset_index(drop=True)
 T=features.trend.to_numpy();Z=features.z.to_numpy();raw=np.column_stack([features.log_vol.to_numpy(),np.abs(T),np.abs(Z)])
 output=P/'runs/pilot_final_20261218';output.mkdir(parents=True,exist_ok=True)
 run_fold(frame,raw,T,Z,split,42,output,epochs=2)
 pred=np.load(output/'predictions_e.npz');at=frame.set_index('decision_utc_ms').loc[pred['timestamp']];cutoff=json.loads((output/'transforms.json').read_text())['training_hit_prevalence']
 mmap=np.memmap(P/'../../studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',dtype='float64',mode='r');base=1625097600000;start=(split['E'][0]-base)//100;end=(split['E'][1]-base)//100;price=mmap[start:end];boundary=float(mmap[end]);observed=at.label_observed.to_numpy(bool);lookup={1:0,2:1,0:2};y=np.array([lookup.get(int(x),0) for x in at.outcome])
 out=[]; exact=DecimalMidpoint()
 for replay_kind in ('raw','calibrated'):
  b=pred['b'] if replay_kind=='raw' else pred['calibrated_b'];d=pred['directions'] if replay_kind=='raw' else pred['calibrated_directions']
  for arm in range(7):
   prob=np.stack([b*d[:,arm],b*(1-d[:,arm]),1-b],axis=1);scores=class_metrics(y[observed],prob[observed]);decisions={int(t//100):(float(bb),float(dd)) for t,bb,dd in zip(pred['timestamp'],b,d[:,arm])};result=replay(price,decisions,cutoff,start_slot=split['E'][0]//100,end_boundary_price=boundary,decimal_direction=exact.direction,grid_origin_ms=0)
   out.append({'arm':arm+1,'replay':replay_kind,'predictive':scores,'gross':result.get('gross_compounded'),'sharpe':result.get('sharpe'),'drawdown':result.get('maximum_drawdown'),'turnover':result.get('turnover'),'complete':result['complete']});print('PILOT_REPLAY',replay_kind,arm+1,'complete',result['complete'],'seconds',round(time.time()-now,1),flush=True)
 (output/'pilot_results.json').write_text(json.dumps({'pilot_only':True,'splits':splits,'metrics':out,'elapsed_seconds':time.time()-now},indent=2));print('PILOT_FINISHED',round(time.time()-now,1),flush=True)
if __name__=='__main__':main()
