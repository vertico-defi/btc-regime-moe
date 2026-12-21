"""Phase 1 production driver. Invoke only after the integrated checks pass."""
from pathlib import Path
import hashlib,json,os,time,subprocess,sys
import numpy as np,pandas as pd,torch
from integration_training import run_fold
from simulator import replay
from decimal_midpoint import DecimalMidpoint
from evaluation import class_metrics
P=Path(__file__).resolve().parent
BASE=1625097600000

def ms(v):return int(pd.Timestamp(v).timestamp()*1000)
def atomic_json(path,obj):
 def clean(v):
  if isinstance(v,dict):return {str(k):clean(x) for k,x in v.items()}
  if isinstance(v,(list,tuple)):return [clean(x) for x in v]
  if isinstance(v,np.generic):return clean(v.item())
  if isinstance(v,float) and not np.isfinite(v):return None
  return v
 tmp=path.with_name(path.name+'.tmp');tmp.write_text(json.dumps(clean(obj),indent=2,allow_nan=False));os.replace(tmp,path)
def main():
 torch.set_num_threads(1);t0=time.monotonic();f=pd.read_csv(P/'data/phase0_corrected.csv');v=pd.read_csv(P/'data/features.csv');assert np.array_equal(f.decision_utc_ms,v.decision_utc_ms)
 trend=v.trend.to_numpy();z=v.z.to_numpy();raw=np.column_stack((v.log_vol.to_numpy(),np.abs(trend),np.abs(z)))
 exact=DecimalMidpoint();source=np.memmap(P/'../../studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',dtype='float64',mode='r');spec=json.loads((P/'split_manifest.json').read_text());runs=P/'runs/phase1';runs.mkdir(parents=True,exist_ok=True)
 for fold in spec['folds']:
  fid=fold['fold'];split={'P':tuple(map(ms,spec['prefix_P']))};split.update({k:tuple(map(ms,fold[k])) for k in ('A','B','C','E')});lo,hi=split['E'];a=(lo-BASE)//100;b=(hi-BASE)//100
  for seed in (42,43,44):
   dest=runs/f'fold{fid}_seed{seed}';dest.mkdir(parents=True,exist_ok=True);print('FOLD_TRAIN_START',fid,seed,flush=True)
   run_fold(f,raw,trend,z,split,seed,dest,epochs=50);p=np.load(dest/'predictions_e.npz');at=f.set_index('decision_utc_ms').loc[p['timestamp']];cutoff=json.loads((dest/'transforms.json').read_text())['training_hit_prevalence'];obs=at.label_observed.to_numpy(bool);lookup={1:0,2:1,0:2};y=np.array([lookup.get(int(x),0) for x in at.outcome]);table=[]
   for mode in ('raw','calibrated'):
    bb=p['b'] if mode=='raw' else p['calibrated_b'];dd=p['directions'] if mode=='raw' else p['calibrated_directions']
    for arm in range(7):
     target=dest/f'{mode}_arm{arm+1}.json'
     if target.exists():
      saved=json.loads(target.read_text())
      if not saved.get('complete'):raise RuntimeError('previous replay incomplete: '+str(target))
      print('REUSE_REPLAY',fid,seed,mode,arm+1,flush=True);continue
     started=time.monotonic();pr=np.stack((bb*dd[:,arm],bb*(1-dd[:,arm]),1-bb),axis=1);predictive=class_metrics(y[obs],pr[obs]);decisions={int(t//100):(float(x),float(w)) for t,x,w in zip(p['timestamp'],bb,dd[:,arm])};r=replay(source[a:b],decisions,cutoff,start_slot=lo//100,end_boundary_price=float(source[b]),decimal_direction=exact.direction,grid_origin_ms=0);r['predictive']=predictive;r['fold']=fid;r['seed']=seed;r['arm']=arm+1;r['mode']=mode;r['elapsed_seconds']=time.monotonic()-started;atomic_json(target,r);print('REPLAY_COMPLETE',fid,seed,mode,arm+1,'seconds',round(r['elapsed_seconds'],1),'complete',r['complete'],flush=True)
   print('FOLD_SEED_COMPLETE',fid,seed,'elapsed_s',round(time.monotonic()-t0,1),flush=True)
 print('ALL_REPLAYS_FINISHED',flush=True)
 subprocess.run([sys.executable,str(P/'generate_review.py')],cwd=P,check=True)
 print('REPORT_COMPLETE',flush=True)
if __name__=='__main__':main()
