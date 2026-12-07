"""Verify all 12 frozen generalists reproduce their saved evaluation forecasts."""
import argparse,hashlib,json
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd,torch
from study import load,features,STEP
from temporal_moe_models import create
from temporal_moe_train import predict
from midpoint_horizons import FOLDS
OUT=Path('runs/full_experts');SRC=Path('runs/temporal_moe')
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--resume',action='store_true');a=p.parse_args();OUT.mkdir(parents=True,exist_ok=True);torch.set_num_threads(1);d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));flow=pd.concat([pd.read_parquet(Path('runs/trade_direction')/p[0].name) for p in paths],ignore_index=True);d=d.merge(flow,on='t',how='left',validate='one_to_one');t=d.t.to_numpy('int64');x,v=features(d,336);z=np.column_stack([x[:,:8],d.gate_direction.to_numpy('float32'),x[:,8:],d.okx_direction.to_numpy('float32')]);anomaly=(t>=pd.Timestamp('2025-06-05T02:00:00Z').value//1000)&(t<pd.Timestamp('2025-06-05T03:00:00Z').value//1000);valid=v&np.isfinite(z).all(1)&~anomaly;breaks=np.r_[True,(np.diff(t)!=STEP)|~valid[1:]|~valid[:-1]];seg=np.cumsum(breaks);seq=pd.Series(valid.astype('int64')).groupby(seg).rolling(32,min_periods=32).sum().reset_index(level=0,drop=True).fillna(0).to_numpy()==32
 for fold,_ in FOLDS:
  for seed in (11,23,37):
   dest=OUT/f'{fold}_{seed}_generalist_verified.json';tag=f'{fold}_{seed}_single_temporal';sel=json.loads((SRC/(tag+'_selection.json')).read_text());source=SRC/f"{tag}_{sel['lr']}_best.pt";fp=SRC/(tag+'_forecasts.parquet');s=sha(source);fhash=sha(fp)
   if a.resume and dest.exists():
    m=json.loads(dest.read_text());assert m['checkpoint_sha256']==s and m['forecast_sha256']==fhash;print('reuse_verified',fold,seed,flush=True);continue
   c=torch.load(source,map_location='cpu',weights_only=False);assert c['best_epoch']==sel['selected_epoch'] and c['manifest']==sel['manifest'];f=pd.read_parquet(fp);ix=np.searchsorted(t,f.t.to_numpy());assert (ix<len(t)).all() and np.array_equal(t[ix],f.t.to_numpy()) and seq[ix].all();xt=torch.tensor(np.nan_to_num(np.clip((z-c['mean'])/c['std'],-20,20)));win=xt.unfold(0,32,1).permute(0,2,1);net=create('single_temporal');net.load_state_dict(c['model']);pred=predict(net,win,ix);err=float(np.max(np.abs(pred-f.prediction_change.to_numpy())));assert err<=2e-6,(fold,seed,err);meta={'fold':fold,'seed':seed,'checkpoint':str(source),'checkpoint_sha256':s,'forecast_sha256':fhash,'scaler_sha256':hashlib.sha256(np.ascontiguousarray(c['mean']).tobytes()+np.ascontiguousarray(c['std']).tobytes()).hexdigest(),'n':len(f),'max_prediction_error':err};dest.write_text(json.dumps(meta,indent=2)+'\n');print('phase=generalist_verified',json.dumps(meta),flush=True)
 print('phase=all_generalists_verified',flush=True)
if __name__=='__main__':main()
