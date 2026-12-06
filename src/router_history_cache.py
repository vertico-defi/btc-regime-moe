"""Cache frozen-expert outputs and ordered versus repeated-row final hidden states."""
import argparse,hashlib,json
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd,torch
from torch.nn import functional as F
from study import load,features,STEP
from historical_targets import midpoint_target,split_masks
from temporal_moe_models import create,DILATIONS
from midpoint_horizons import FOLDS
ROOT=Path('runs/router_history');MODELS=Path('runs/temporal_moe')
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def hidden(m,x):
 z=x.transpose(1,2)
 for conv,dilation in zip(m.convs,DILATIONS):z=torch.tanh(conv(F.pad(z,(2*dilation,0))))
 return z[:,:,-1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--resume',action='store_true');p.add_argument('--folds',default='');p.add_argument('--seeds',default='11,23,37');a=p.parse_args();ROOT.mkdir(parents=True,exist_ok=True);torch.set_num_threads(1);print('phase=prepare_cache',flush=True)
 d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));flow=pd.concat([pd.read_parquet(Path('runs/trade_direction')/p[0].name) for p in paths],ignore_index=True);d=d.merge(flow,on='t',how='left',validate='one_to_one');t=d.t.to_numpy('int64');x,v=features(d,336);z=np.column_stack([x[:,:8],d.gate_direction.to_numpy('float32'),x[:,8:],d.okx_direction.to_numpy('float32')]);anomaly=(t>=pd.Timestamp('2025-06-05T02:00:00Z').value//1000)&(t<pd.Timestamp('2025-06-05T03:00:00Z').value//1000);valid=v&np.isfinite(z).all(1)&~anomaly;breaks=np.r_[True,(np.diff(t)!=STEP)|~valid[1:]|~valid[:-1]];seg=np.cumsum(breaks);seq=pd.Series(valid.astype('int64')).groupby(seg).rolling(32,min_periods=32).sum().reset_index(level=0,drop=True).fillna(0).to_numpy()==32;actual,ok=midpoint_target(t,d.mid.to_numpy(float),d.gvalid.fillna(False),2);y=(actual-d.mid.to_numpy(float)).astype('float32');eligible=seq&ok&~anomaly
 for fold,stop in FOLDS:
  if a.folds and fold not in a.folds.split(','):continue
  inner=(pd.Timestamp(fold,tz='UTC')-pd.Timedelta(days=30)).strftime('%Y-%m-%d');tr,va,ev=split_masks(t,t+2*STEP,eligible,inner,fold,stop);ii=np.flatnonzero(tr);vv=np.flatnonzero(va);ee=np.flatnonzero(ev);indices=np.concatenate((ii,vv,ee));n=len(indices);splits=np.concatenate([np.zeros(len(ii),dtype='int8'),np.ones(len(vv),dtype='int8'),np.full(len(ee),2,dtype='int8')]);assert np.all(np.diff(indices)>0)
  for seed in map(int,a.seeds.split(',')):
   dst=ROOT/f'{fold}_{seed}_cache.npz';meta=ROOT/f'{fold}_{seed}_cache.json';tag=f'{fold}_{seed}_temporal_moe';selection=json.loads((MODELS/(tag+'_selection.json')).read_text());source=MODELS/f"{tag}_{selection['lr']}_best.pt";checkpoint_hash=sha(source)
   if a.resume and dst.exists() and meta.exists():
    m=json.loads(meta.read_text());assert m['source_checkpoint_sha256']==checkpoint_hash and m['cache_sha256']==sha(dst);print('reuse_cache',fold,seed,flush=True);continue
   c=torch.load(source,map_location='cpu',weights_only=False);assert c['best_epoch']==selection['selected_epoch'] and c['manifest']==selection['manifest'];net=create('temporal_moe');net.load_state_dict(c['model']);net.eval();xt=torch.tensor(np.nan_to_num(np.clip((z-c['mean'])/c['std'],-20,20)));win=xt.unfold(0,32,1).permute(0,2,1);current=np.empty((n,18),np.float32);hist=np.empty((n,7),np.float32);control=np.empty((n,7),np.float32);expert=np.empty((n,3),np.float32);original=np.empty(n,np.float32);offset=0
   with torch.no_grad():
    for batch in np.array_split(indices,max(1,int(np.ceil(n/2048)))):
     w=win[batch-31];cur=w[:,-1,:];rep=cur[:,None,:].expand(-1,32,-1);gh=hidden(net.g,w[:,:,:9]);xh=hidden(net.x,w);gr=hidden(net.g,rep[:,:,:9]);xr=hidden(net.x,rep);g=net.g.head(gh);cross=net.x.head(xh);e=torch.cat((torch.zeros_like(g),g,cross),dim=1);weight=net.router(cur).softmax(1);k=len(batch);current[offset:offset+k]=cur.numpy();hist[offset:offset+k]=torch.cat((gh,xh),1).numpy();control[offset:offset+k]=torch.cat((gr,xr),1).numpy();expert[offset:offset+k]=e.numpy();original[offset:offset+k]=(e*weight).sum(1).numpy();offset+=k
   saved=pd.read_parquet(MODELS/(tag+'_forecasts.parquet'));assert np.array_equal(t[ee],saved.t.to_numpy()) and np.array_equal(y[ee],saved.actual_change.to_numpy());err=np.max(np.abs(original[splits==2]-saved.prediction_change.to_numpy()));assert err<=2e-6,(fold,seed,float(err));tmp=dst.with_suffix('.tmp')
   with tmp.open('wb') as f:np.savez_compressed(f,t=t[indices],y=y[indices],split=splits,current=current,history=hist,control=control,experts=expert,original=original)
   tmp.replace(dst);stats={'fold':fold,'seed':seed,'train':len(ii),'validation':len(vv),'evaluation':len(ee),'source_checkpoint_sha256':checkpoint_hash,'cache_sha256':sha(dst),'max_original_forecast_error':float(err),'source_checkpoint':str(source)};meta.write_text(json.dumps(stats,indent=2)+'\n');print('phase=cache_complete',json.dumps(stats),flush=True)
 print('phase=all_caches_complete',flush=True)
if __name__=='__main__':main()
