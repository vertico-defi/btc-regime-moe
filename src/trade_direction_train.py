"""Matched-origin current-training 60s midpoint regressors, with and without side flow."""
import argparse,hashlib,json,random,subprocess
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd,torch
from study import load,features,MoE,STEP
from midpoint_analysis import fold_mask
from historical_targets import midpoint_target,split_masks
from historical_extensions import make_model
from baseline_extended import atomic_save

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',default='runs/trade_direction');p.add_argument('--resume',action='store_true');p.add_argument('--epochs',type=int,default=20);p.add_argument('--patience',type=int,default=4);p.add_argument('--folds',default='');p.add_argument('--seeds',default='11,23,37');a=p.parse_args();out=Path(a.out);torch.set_num_threads(2);print('phase=direction_data_validation',flush=True)
 d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));depth_paths=[Path('runs/historical_depth')/p[0].name for p in paths];dep=pd.concat([pd.read_parquet(p,columns=['t']+[f'{v}_depth{i}' for v in ('gate','okx') for i in range(3)]) for p in depth_paths],ignore_index=True);d=d.merge(dep,on='t',how='left',validate='one_to_one',sort=False);direction_files=[out/p[0].name for p in paths];flow=pd.concat([pd.read_parquet(p) for p in direction_files],ignore_index=True);d=d.merge(flow,on='t',how='left',validate='one_to_one',sort=False);t=d.t.to_numpy('int64');x,v=features(d,336);mask,_=fold_mask(d,x,v);dep=d[[f'{venue}_depth{i}' for venue in ('gate','okx') for i in range(3)]].to_numpy('float32');past=np.r_[False,np.isfinite(x[:-1,8:]).all(1)&np.isfinite(dep[:-1,3:]).all(1)];actual,ok=midpoint_target(t,d.mid.to_numpy(float),d.gvalid.fillna(False),2);y=(actual-d.mid.to_numpy(float)).astype('float32');gd=d.gate_direction.to_numpy('float32');od=d.okx_direction.to_numpy('float32');prior=np.r_[False,(np.diff(t)==STEP)&np.isfinite(od[:-1])];eligible=mask&np.isfinite(dep).all(1)&past&ok&np.isfinite(gd)&np.isfinite(od)&prior;xx=np.column_stack([x[:,:8],gd,x[:,8:],od]);data={};
 for name,a0,off in [('base',x,8),('direction',xx,9)]:
  delayed=a0.copy();delayed[1:,off:]=a0[:-1,off:];delayed[1:,off]=d.omid.to_numpy()[:-1]-d.mid.to_numpy()[1:];delayed[1:,off+5]=(t[1:]-d.obook_us.to_numpy()[:-1])/1e6;delayed[0,off:]=np.nan;data[name]=(a0,delayed,off)
 manifest=hashlib.sha256(''.join(hashlib.sha256(p.read_bytes()).hexdigest() for p in direction_files).encode()).hexdigest();commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();print('phase=direction_training',flush=True)
 folds=[('2025-07-01','2025-10-01'),('2025-10-01','2026-01-01'),('2026-01-01','2026-04-01'),('2026-04-01','2026-07-01')]
 for start,stop in folds:
  if a.folds and start not in a.folds.split(','):continue
  inner=(pd.Timestamp(start,tz='UTC')-pd.Timedelta(days=30)).strftime('%Y-%m-%d');tr,va,ev=split_masks(t,t+2*STEP,eligible,inner,start,stop);ii=np.flatnonzero(tr);vv=np.flatnonzero(va);ee=np.flatnonzero(ev);print(json.dumps({'fold':start,'train':len(ii),'validation':len(vv),'evaluation':len(ee)}),flush=True);yt=torch.tensor(y)
  for feature,(z,zd,ng) in data.items():
   mean=z[ii].mean(0);std=z[ii].std(0);std[std<1e-6]=1;xt=torch.tensor(np.clip((z-mean)/std,-20,20));td=torch.tensor(np.clip((zd-mean)/std,-20,20))
   for seed in map(int,a.seeds.split(',')):
    ref=pd.read_parquet(f'runs/historical_extensions/h2_{start}_{seed}_basic_nonlinear_forecasts.parquet',columns=['t','actual_change']);pos=np.searchsorted(ref.t.to_numpy(),t[ee]);assert (pos<len(ref)).all() and np.array_equal(ref.t.to_numpy()[pos],t[ee]) and np.array_equal(ref.actual_change.to_numpy()[pos],y[ee]);
    for name in ('nonlinear','moe'):
     prefix=f'{start}_{seed}_{feature}_{name}';sel=out/f'{prefix}_selection.json';forecast=out/f'{prefix}_forecasts.parquet'
     if a.resume and sel.exists() and forecast.exists():print('reuse',prefix,flush=True);continue
     for lr in (.001,.005):
      tag=f'{prefix}_{lr}';latest=out/(tag+'_latest.pt');bestfile=out/(tag+'_best.pt');random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);net=make_model(name,z.shape[1],ng);opt=torch.optim.Adam(net.parameters(),lr=lr);begin=0;best=float('inf');best_epoch=0;stale=0;curve=[]
      if a.resume and latest.exists():
       c=torch.load(latest,map_location='cpu',weights_only=False)
       if c['manifest']!=manifest or c['epochs_limit']!=a.epochs or c['patience']!=a.patience:raise ValueError('resume configuration differs')
       net.load_state_dict(c['model']);opt.load_state_dict(c['optimizer']);begin=c['epoch'];best=c['best'];best_epoch=c['best_epoch'];stale=c['stale'];curve=c['curve'];np.random.set_state(c['numpy_rng']);random.setstate(c['python_rng']);torch.set_rng_state(c['torch_rng'])
      for epoch in range(begin+1,a.epochs+1):
       if stale>=a.patience:break
       net.train();order=np.random.permutation(ii)
       for batch in np.array_split(order,max(1,int(np.ceil(len(order)/8192)))):
        opt.zero_grad();loss=(net(xt[batch]).reshape(-1)-yt[batch]).abs().mean();loss.backward();opt.step()
       net.eval()
       with torch.no_grad():score=float((net(xt[vv]).reshape(-1)-yt[vv]).abs().mean())
       improved=score<best-1e-6
       if improved:best=score;best_epoch=epoch;stale=0
       else:stale+=1
       curve.append({'epoch':epoch,'validation_mae':score});ck={'model':net.state_dict(),'optimizer':opt.state_dict(),'epoch':epoch,'best':best,'best_epoch':best_epoch,'stale':stale,'curve':curve,'mean':mean,'std':std,'fold':start,'seed':seed,'name':name,'feature':feature,'lr':lr,'numpy_rng':np.random.get_state(),'python_rng':random.getstate(),'torch_rng':torch.get_rng_state(),'manifest':manifest,'epochs_limit':a.epochs,'patience':a.patience,'git_commit':commit};atomic_save(ck,latest)
       if improved:atomic_save(ck,bestfile)
       print(json.dumps({'fold':start,'seed':seed,'feature':feature,'model':name,'lr':lr,'epoch':epoch,'validation_mae':score}),flush=True)
     opts=[torch.load(out/f'{prefix}_{lr}_best.pt',map_location='cpu',weights_only=False) for lr in (.001,.005)];c=min(opts,key=lambda z:z['best']);net=make_model(name,z.shape[1],ng);net.load_state_dict(c['model']);net.eval()
     with torch.no_grad():pred=net(xt[ee]).reshape(-1).numpy();delay=net(td[ee]).reshape(-1).numpy()
     pd.DataFrame({'t':t[ee],'actual_change':y[ee],'current_prediction':pred,'delayed_prediction':delay}).to_parquet(forecast,index=False);sel.write_text(json.dumps({'fold':start,'seed':seed,'feature':feature,'model':name,'lr':c['lr'],'selected_epoch':c['best_epoch'],'validation_mae':c['best'],'n':len(ee),'manifest':manifest},indent=2));print('completed',prefix,flush=True)
 print('phase=direction_training_complete',flush=True)
if __name__=='__main__':main()
