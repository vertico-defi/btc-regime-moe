"""Capacity-controlled neural experts and matched chronological training."""
import argparse,hashlib,json,random,subprocess
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd,torch
from study import load,features,STEP
from midpoint_analysis import fold_mask
from historical_targets import midpoint_target,split_masks
from baseline_extended import atomic_save

class NeuralExperts(torch.nn.Module):
 def __init__(self,n):
  super().__init__();self.n=n
  specs=[(9,8),(18,8)] if n==2 else [(9,3),(9,3),(18,4),(18,4)]
  self.experts=torch.nn.ModuleList([torch.nn.Sequential(torch.nn.Linear(i,h),torch.nn.Tanh(),torch.nn.Linear(h,1)) for i,h in specs]);self.router=torch.nn.Sequential(torch.nn.Linear(18,12),torch.nn.Tanh(),torch.nn.Linear(12,n+1))
 def components(self,x):
  e=[torch.zeros_like(x[:,:1])]+[m(x[:,:9] if m[0].in_features==9 else x) for m in self.experts];return torch.cat(e,1),self.router(x)
 def forward(self,x):
  e,logits=self.components(x);return (e*torch.softmax(logits,dim=1)).sum(1,keepdim=True)
class Single(torch.nn.Module):
 def __init__(self):super().__init__();self.net=torch.nn.Sequential(torch.nn.Linear(18,26),torch.nn.Tanh(),torch.nn.Linear(26,1))
 def forward(self,x):return self.net(x)
def model(name):return Single() if name=='single' else NeuralExperts(2 if name=='two' else 4)
def counts():
 expected={'two':517,'four':523,'single':521};actual={k:sum(p.numel() for p in model(k).parameters()) for k in expected};assert actual==expected,(actual,expected);return actual

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',default='runs/neural_experts');p.add_argument('--resume',action='store_true');p.add_argument('--epochs',type=int,default=20);p.add_argument('--patience',type=int,default=4);p.add_argument('--folds',default='');p.add_argument('--seeds',default='11,23,37');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True);print('parameter_counts',json.dumps(counts()),flush=True);torch.set_num_threads(2)
 d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));depth_paths=[Path('runs/historical_depth')/p[0].name for p in paths];dep=pd.concat([pd.read_parquet(p,columns=['t']+[f'{v}_depth{i}' for v in ('gate','okx') for i in range(3)]) for p in depth_paths],ignore_index=True);d=d.merge(dep,on='t',how='left',validate='one_to_one',sort=False);direction_files=[Path('runs/trade_direction')/p[0].name for p in paths];flow=pd.concat([pd.read_parquet(p) for p in direction_files]);d=d.merge(flow,on='t',how='left',validate='one_to_one',sort=False);t=d.t.to_numpy('int64');x,v=features(d,336);mask,_=fold_mask(d,x,v);dep=d[[f'{venue}_depth{i}' for venue in ('gate','okx') for i in range(3)]].to_numpy('float32');past=np.r_[False,np.isfinite(x[:-1,8:]).all(1)&np.isfinite(dep[:-1,3:]).all(1)];actual,ok=midpoint_target(t,d.mid.to_numpy(float),d.gvalid.fillna(False),2);y=(actual-d.mid.to_numpy(float)).astype('float32');gd=d.gate_direction.to_numpy('float32');od=d.okx_direction.to_numpy('float32');prior=np.r_[False,(np.diff(t)==STEP)&np.isfinite(od[:-1])];eligible=mask&np.isfinite(dep).all(1)&past&ok&np.isfinite(gd)&np.isfinite(od)&prior;z=np.column_stack([x[:,:8],gd,x[:,8:],od]);zd=z.copy();zd[1:,9:]=z[:-1,9:];zd[1:,9]=d.omid.to_numpy()[:-1]-d.mid.to_numpy()[1:];zd[1:,14]=(t[1:]-d.obook_us.to_numpy()[:-1])/1e6;zd[0,9:]=np.nan;manifest=hashlib.sha256(''.join(hashlib.sha256(p.read_bytes()).hexdigest() for p in direction_files).encode()).hexdigest();commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();print('phase=neural_expert_training',flush=True)
 folds=[('2025-07-01','2025-10-01'),('2025-10-01','2026-01-01'),('2026-01-01','2026-04-01'),('2026-04-01','2026-07-01')]
 for start,stop in folds:
  if a.folds and start not in a.folds.split(','):continue
  inner=(pd.Timestamp(start,tz='UTC')-pd.Timedelta(days=30)).strftime('%Y-%m-%d');tr,va,ev=split_masks(t,t+2*STEP,eligible,inner,start,stop);ii=np.flatnonzero(tr);vv=np.flatnonzero(va);ee=np.flatnonzero(ev);print(json.dumps({'fold':start,'train':len(ii),'validation':len(vv),'evaluation':len(ee)}),flush=True);mean=z[ii].mean(0);std=z[ii].std(0);std[std<1e-6]=1;xt=torch.tensor(np.clip((z-mean)/std,-20,20));td=torch.tensor(np.clip((zd-mean)/std,-20,20));yt=torch.tensor(y)
  cuts={'spread':np.quantile(z[ii,0],[1/3,2/3]).tolist(),'volatility':np.quantile(z[ii,7],[1/3,2/3]).tolist()};spread_bin=np.searchsorted(cuts['spread'],z[ee,0],side='right');vol_bin=np.searchsorted(cuts['volatility'],z[ee,7],side='right');(out/f'{start}_regimes.json').write_text(json.dumps({'fold':start,'training_only_tercile_cuts':cuts,'ties':'searchsorted right; duplicate cuts may yield empty bins'},indent=2))
  for seed in map(int,a.seeds.split(',')):
   ref=pd.read_parquet(f'runs/trade_direction/{start}_{seed}_direction_moe_forecasts.parquet');assert np.array_equal(ref.t.to_numpy(),t[ee]) and np.array_equal(ref.actual_change.to_numpy(),y[ee])
   for name in ['two','four','single']:
    prefix=f'{start}_{seed}_{name}';sel=out/f'{prefix}_selection.json';forecast=out/f'{prefix}_forecasts.parquet'
    if a.resume and sel.exists() and forecast.exists():print('reuse',prefix,flush=True);continue
    for lr in (.001,.005):
     tag=f'{prefix}_{lr}';latest=out/(tag+'_latest.pt');bestfile=out/(tag+'_best.pt');random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);net=model(name);opt=torch.optim.Adam(net.parameters(),lr=lr);begin=0;best=float('inf');best_epoch=0;stale=0;curve=[]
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
      curve.append({'epoch':epoch,'validation_mae':score});ck={'model':net.state_dict(),'optimizer':opt.state_dict(),'scheduler':None,'epoch':epoch,'best':best,'best_epoch':best_epoch,'stale':stale,'curve':curve,'mean':mean,'std':std,'fold':start,'seed':seed,'name':name,'lr':lr,'numpy_rng':np.random.get_state(),'python_rng':random.getstate(),'torch_rng':torch.get_rng_state(),'manifest':manifest,'epochs_limit':a.epochs,'patience':a.patience,'git_commit':commit,'regime_cuts':cuts};atomic_save(ck,latest)
      if improved:atomic_save(ck,bestfile)
      print(json.dumps({'fold':start,'seed':seed,'model':name,'lr':lr,'epoch':epoch,'validation_mae':score}),flush=True)
    opts=[torch.load(out/f'{prefix}_{lr}_best.pt',map_location='cpu',weights_only=False) for lr in (.001,.005)];c=min(opts,key=lambda z:z['best']);net=model(name);net.load_state_dict(c['model']);net.eval();data={'t':t[ee],'actual_change':y[ee],'spread_bin':spread_bin.astype('int8'),'volatility_bin':vol_bin.astype('int8')}
    for timing,tx in [('current',xt),('delayed',td)]:
     with torch.no_grad():
      if name=='single':data[timing+'_prediction']=net(tx[ee]).reshape(-1).numpy()
      else:
       expert,logits=net.components(tx[ee]);weights=logits.softmax(1);data[timing+'_prediction']=(expert*weights).sum(1).numpy()
       for i in range(net.n+1):
        data[f'{timing}_weight_{i}']=weights[:,i].numpy();l=logits.clone();l[:,i]=-torch.inf;data[f'{timing}_without_{i}']=(expert*l.softmax(1)).sum(1).numpy()
    pd.DataFrame(data).to_parquet(forecast,index=False);sel.write_text(json.dumps({'fold':start,'seed':seed,'model':name,'lr':c['lr'],'selected_epoch':c['best_epoch'],'validation_mae':c['best'],'n':len(ee),'parameter_count':counts()[name],'manifest':manifest},indent=2));print('completed',prefix,flush=True)
 print('phase=neural_expert_training_complete',flush=True)
if __name__=='__main__':main()
