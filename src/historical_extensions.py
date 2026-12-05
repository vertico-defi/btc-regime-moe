"""Direct-horizon and depth experiment with validation-selected checkpoints."""
import argparse,hashlib,json,random,subprocess
from pathlib import Path
from argparse import Namespace
import numpy as np,pandas as pd,torch
from study import load,features,MoE,STEP
from midpoint_analysis import fold_mask
from historical_targets import midpoint_target,split_masks,conservative_net_long
from baseline_extended import atomic_save

def make_model(name,n,ng):
 if name=='linear':return torch.nn.Linear(n,1)
 if name=='nonlinear':return torch.nn.Sequential(torch.nn.Linear(n,12),torch.nn.Tanh(),torch.nn.Linear(12,1))
 return MoE(n,ng,True)

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',default='runs/historical_extensions');p.add_argument('--depth-dir',default='runs/historical_depth');p.add_argument('--epochs',type=int,default=20);p.add_argument('--patience',type=int,default=4);p.add_argument('--resume',action='store_true');p.add_argument('--horizons',default='2,10,30');p.add_argument('--folds',default='');p.add_argument('--seeds',default='11,23,37');p.add_argument('--models',default='linear,nonlinear,moe');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True);torch.set_num_threads(2)
 print('phase=extension_data_validation',flush=True);d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));depth_paths=[Path(a.depth_dir)/p[0].name for p in paths]
 if not all(p.exists() for p in depth_paths):raise ValueError('depth cache incomplete')
 depth=pd.concat([pd.read_parquet(p) for p in depth_paths],ignore_index=True);d=d.merge(depth,on='t',how='left',validate='one_to_one',sort=False);t=d.t.to_numpy('int64');base=d.mid.to_numpy(float);x,valid=features(d,336);mask,_=fold_mask(d,x,valid);gdepth=d[[f'gate_depth{i}' for i in range(3)]].to_numpy('float32');odepth=d[[f'okx_depth{i}' for i in range(3)]].to_numpy('float32');xdepth=np.column_stack([x[:,:8],gdepth,x[:,8:],odepth]);past=np.r_[False,np.isfinite(x[:-1,8:]).all(1)&np.isfinite(odepth[:-1]).all(1)];eligible=mask&np.isfinite(xdepth).all(1)&past
 manifest=hashlib.sha256(json.dumps([(p[0].name,p[0].stat().st_size,p[1].name,p[1].stat().st_size,p[2].name,p[2].stat().st_size,q.stat().st_size) for p,q in zip(paths,depth_paths)],sort_keys=True).encode()).hexdigest()
 try:commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
 except Exception:commit='unknown'
 folds=[('2025-07-01','2025-10-01'),('2025-10-01','2026-01-01'),('2026-01-01','2026-04-01'),('2026-04-01','2026-07-01')];print('phase=extensions_training',flush=True)
 for h in map(int,a.horizons.split(',')):
  actual,target_ok=midpoint_target(t,base,d.gvalid.fillna(False),h);y=(actual-base).astype('float32');target_time=t+h*STEP;all_eligible=eligible&target_ok
  # Same origin mask across basic and depth, including delayed OKX features.
  for start,stop in folds:
   if a.folds and start not in a.folds.split(','):continue
   lo=pd.Timestamp(start,tz='UTC');inner=lo-pd.Timedelta(days=30);tr,va,ev=split_masks(t,target_time,all_eligible,inner.strftime('%Y-%m-%d'),start,stop);ii=np.flatnonzero(tr);vv=np.flatnonzero(va);ee=np.flatnonzero(ev);print(json.dumps({'horizon_steps':h,'fold':start,'train':len(ii),'validation':len(vv),'evaluation':len(ee)}),flush=True)
   if min(len(ii),len(vv),len(ee))==0:raise ValueError('empty fold')
   for feature_set,xx,ng in [('basic',x,8),('depth',xdepth,11)]:
    n=xx.shape[1];mean=xx[ii].mean(0);std=xx[ii].std(0);std[std<1e-6]=1;xt=torch.tensor(np.clip((xx-mean)/std,-20,20));yt=torch.tensor(y)
    for seed in map(int,a.seeds.split(',')):
     for name in a.models.split(','):
      for lr in (.001,.005):
       tag=f'h{h}_{start}_{seed}_{feature_set}_{name}_{lr}';latest=out/(tag+'_latest.pt');bestfile=out/(tag+'_best.pt');random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);net=make_model(name,n,ng);opt=torch.optim.Adam(net.parameters(),lr=lr);begin=0;best=float('inf');best_epoch=0;stale=0;curve=[]
       if a.resume and latest.exists():
        c=torch.load(latest,map_location='cpu',weights_only=False)
        if c['manifest']!=manifest or c['epochs_limit']!=a.epochs or c['patience']!=a.patience:raise ValueError('resume configuration or input manifest mismatch')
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
        curve.append({'epoch':epoch,'validation_mae':score});ck={'model':net.state_dict(),'optimizer':opt.state_dict(),'scheduler':None,'epoch':epoch,'best':best,'best_epoch':best_epoch,'stale':stale,'curve':curve,'mean':mean,'std':std,'horizon_steps':h,'features':feature_set,'fold':start,'seed':seed,'name':name,'lr':lr,'numpy_rng':np.random.get_state(),'python_rng':random.getstate(),'torch_rng':torch.get_rng_state(),'manifest':manifest,'epochs_limit':a.epochs,'patience':a.patience,'git_commit':commit}
        atomic_save(ck,latest)
        if improved:atomic_save(ck,bestfile)
        print(json.dumps({'horizon':h*30,'fold':start,'features':feature_set,'seed':seed,'model':name,'lr':lr,'epoch':epoch,'validation_mae':score,'best_epoch':best_epoch}),flush=True)
      candidates=[torch.load(out/f'h{h}_{start}_{seed}_{feature_set}_{name}_{lr}_best.pt',map_location='cpu',weights_only=False) for lr in (.001,.005)];chosen=min(candidates,key=lambda c:c['best']);net=make_model(name,n,ng);net.load_state_dict(chosen['model']);net.eval()
      # Delay previous OKX features and recompute cross-venue difference and age.
      delayed=xx[ee].copy();prior=xx[ee-1];offset=8 if feature_set=='basic' else 11;delayed[:,offset:]=prior[:,offset:];delayed[:,offset]=d.omid.to_numpy()[ee-1]-base[ee];delayed[:,offset+5]=(t[ee]-d.obook_us.to_numpy()[ee-1])/1e6
      with torch.no_grad():pred=net(xt[ee]).reshape(-1).numpy();dv=net(torch.tensor(np.clip((delayed-mean)/std,-20,20))).reshape(-1).numpy();pv=net(xt[vv]).reshape(-1).numpy()
      cuts=np.quantile(pv,[.5,.8,.9,.95]);exit_idx=np.searchsorted(t,target_time[ee]);entry=d.gate_ask.to_numpy()[ee];exit_bid=d.gate_bid.to_numpy()[exit_idx];netret,liquid=conservative_net_long(entry,exit_bid,d.gate_ask_qty.to_numpy()[ee],d.gate_bid_qty.to_numpy()[exit_idx]);frame=pd.DataFrame({'t':t[ee],'actual_change':y[ee],'prediction_change':pred,'delay_prediction_change':dv,'net_return_at_horizon':netret,'sufficient_top_depth':liquid});frame.to_parquet(out/f'h{h}_{start}_{seed}_{feature_set}_{name}_forecasts.parquet',index=False)
      (out/f'h{h}_{start}_{seed}_{feature_set}_{name}_selection.json').write_text(json.dumps({'horizon_seconds':h*30,'fold':start,'seed':seed,'features':feature_set,'model':name,'lr':chosen['lr'],'selected_epoch':chosen['best_epoch'],'validation_mae':chosen['best'],'n':len(ee),'mae':float(np.mean(abs(y[ee]-pred))),'delayed_mae':float(np.mean(abs(y[ee]-dv))),'persistence_mae':float(np.mean(abs(y[ee]))),'validation_signal_thresholds_usdt':cuts.tolist(),'size_btc':.001,'fee_per_side':.0005,'manifest':manifest},indent=2))
 print('phase=extensions_complete',flush=True)
if __name__=='__main__':main()
