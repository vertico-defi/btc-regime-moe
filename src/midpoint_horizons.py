"""Direct 18-input midpoint horizons with gap-safe labels and resumable training."""
import argparse,hashlib,json,random,subprocess
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd,torch
from study import load,features,STEP
from historical_targets import midpoint_target,split_masks
from baseline_extended import atomic_save
from neural_experts import model
FOLDS=[('2025-07-01','2025-10-01'),('2025-10-01','2026-01-01'),('2026-01-01','2026-04-01'),('2026-04-01','2026-07-01')]
HORIZONS=[30,60,120,300,900]
def digest(paths):
 h=hashlib.sha256()
 for p in paths:
  h.update(str(p).encode())
  with p.open('rb') as f:
   for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',default='runs/midpoint_horizons');p.add_argument('--resume',action='store_true');p.add_argument('--inventory-only',action='store_true');p.add_argument('--epochs',type=int,default=20);p.add_argument('--patience',type=int,default=4);p.add_argument('--horizons',default='30,60,120,300,900');p.add_argument('--folds',default='');p.add_argument('--seeds',default='11,23,37');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True);torch.set_num_threads(1);print('phase=data_validation',flush=True)
 d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));flowfiles=[Path('runs/trade_direction')/p[0].name for p in paths];flow=pd.concat([pd.read_parquet(p) for p in flowfiles],ignore_index=True);d=d.merge(flow,on='t',how='left',validate='one_to_one');t=d.t.to_numpy('int64');x,v=features(d,336);gd=d.gate_direction.to_numpy('float32');od=d.okx_direction.to_numpy('float32');prev=np.r_[False,v[:-1]&(np.diff(t)==STEP)];px=np.r_[False,np.isfinite(x[:-1,8:]).all(1)&np.isfinite(od[:-1])];anomaly=(t>=pd.Timestamp('2025-06-05T02:00:00Z').value//1000)&(t<pd.Timestamp('2025-06-05T03:00:00Z').value//1000);eligible=v&prev&px&np.isfinite(x).all(1)&np.isfinite(gd)&np.isfinite(od)&~anomaly;z=np.column_stack([x[:,:8],gd,x[:,8:],od]);data={};inventory=[]
 for h in HORIZONS:
  actual,ok=midpoint_target(t,d.mid.to_numpy(float),d.gvalid.fillna(False),h//30);y=(actual-d.mid.to_numpy(float)).astype('float32');data[h]=(y,eligible&ok)
  for start,stop in FOLDS:
   inner=(pd.Timestamp(start,tz='UTC')-pd.Timedelta(days=30)).strftime('%Y-%m-%d');tr,va,ev=split_masks(t,t+h*1_000_000,eligible&ok,inner,start,stop);inventory.append({'horizon_seconds':h,'fold':start,'train':int(tr.sum()),'validation':int(va.sum()),'evaluation':int(ev.sum()),'evaluation_dates':int(pd.to_datetime(t[ev],unit='us',utc=True).normalize().nunique())})
 result={'supported':inventory,'pending':[{'horizon_seconds':h,'reason':'verified development sub-30s Gate books cover only nine restored dates; they cannot supply all four training and inner-validation splits','native_dates':['2025-09-26','2025-09-27','2025-09-28','2026-06-02','2026-06-03','2026-06-04','2026-06-27','2026-06-28','2026-06-29']} for h in (5,15)],'cutoff':'outcome strictly before split boundary; gap-safe Gate path','inputs':'18 existing causal features; no book-walk requirement'};(out/'coverage.json').write_text(json.dumps(result,indent=2)+'\n');print('phase=target_inventory_complete',json.dumps(result),flush=True)
 if a.inventory_only:return
 manifest=digest(flowfiles+[p[3] for p in paths]);commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
 for h in map(int,a.horizons.split(',')):
  if h not in data:raise ValueError('unsupported horizon')
  y,eligible_h=data[h];yt=torch.tensor(y)
  for start,stop in FOLDS:
   if a.folds and start not in a.folds.split(','):continue
   inner=(pd.Timestamp(start,tz='UTC')-pd.Timedelta(days=30)).strftime('%Y-%m-%d');tr,va,ev=split_masks(t,t+h*1_000_000,eligible_h,inner,start,stop);ii=np.flatnonzero(tr);vv=np.flatnonzero(va);ee=np.flatnonzero(ev);assert min(len(ii),len(vv),len(ee))>0;mean=z[ii].mean(0);std=z[ii].std(0);std[std<1e-6]=1;xt=torch.tensor(np.nan_to_num(np.clip((z-mean)/std,-20,20)))
   for seed in map(int,a.seeds.split(',')):
    for name in ('two','single'):
     prefix=f'h{h}_{start}_{seed}_{name}';sel=out/(prefix+'_selection.json');forecast=out/(prefix+'_forecasts.parquet')
     if a.resume and sel.exists() and forecast.exists():
      assert json.loads(sel.read_text())['manifest']==manifest;print('reuse',prefix,flush=True);continue
     for lr in (.001,.005):
      tag=f'{prefix}_{lr}';latest=out/(tag+'_latest.pt');bestfile=out/(tag+'_best.pt');random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);net=model(name);opt=torch.optim.Adam(net.parameters(),lr=lr);begin=0;best=float('inf');best_epoch=0;stale=0;curve=[]
      if a.resume and latest.exists():
       c=torch.load(latest,map_location='cpu',weights_only=False);assert c['manifest']==manifest and c['epochs_limit']==a.epochs and c['patience']==a.patience;net.load_state_dict(c['model']);opt.load_state_dict(c['optimizer']);begin=c['epoch'];best=c['best'];best_epoch=c['best_epoch'];stale=c['stale'];curve=c['curve'];np.random.set_state(c['numpy_rng']);random.setstate(c['python_rng']);torch.set_rng_state(c['torch_rng'])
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
       curve.append({'epoch':epoch,'validation_mae':score});ck={'model':net.state_dict(),'optimizer':opt.state_dict(),'scheduler':None,'epoch':epoch,'best':best,'best_epoch':best_epoch,'stale':stale,'curve':curve,'mean':mean,'std':std,'horizon_seconds':h,'fold':start,'seed':seed,'name':name,'lr':lr,'numpy_rng':np.random.get_state(),'python_rng':random.getstate(),'torch_rng':torch.get_rng_state(),'manifest':manifest,'epochs_limit':a.epochs,'patience':a.patience,'git_commit':commit};atomic_save(ck,latest)
       if improved:atomic_save(ck,bestfile)
       print(json.dumps({'phase':'train','horizon_seconds':h,'fold':start,'seed':seed,'model':name,'lr':lr,'epoch':epoch,'validation_mae':score}),flush=True)
     opts=[torch.load(out/f'{prefix}_{lr}_best.pt',map_location='cpu',weights_only=False) for lr in (.001,.005)];c=min(opts,key=lambda c:c['best']);net=model(name);net.load_state_dict(c['model']);net.eval()
     with torch.no_grad():pred=net(xt[ee]).reshape(-1).numpy()
     pd.DataFrame({'t':t[ee],'actual_change':y[ee],'prediction_change':pred}).to_parquet(forecast,index=False);sel.write_text(json.dumps({'horizon_seconds':h,'fold':start,'seed':seed,'model':name,'lr':c['lr'],'selected_epoch':c['best_epoch'],'validation_mae':c['best'],'n':len(ee),'manifest':manifest},indent=2));print('completed',prefix,flush=True)
 print('phase=training_complete',flush=True)
if __name__=='__main__':main()
