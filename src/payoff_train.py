"""Out-of-fold expected-net-payoff regressors, fixed rule: predicted USDT > 0."""
import argparse,hashlib,json,random,subprocess
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd,torch
from study import load,features,STEP
from midpoint_analysis import fold_mask
from historical_targets import split_masks
from baseline_extended import atomic_save

class PayoffMoE(torch.nn.Module):
 def __init__(self):
  super().__init__();self.base=torch.nn.Parameter(torch.zeros(1));self.g=torch.nn.Linear(8,1);self.x=torch.nn.Linear(16,1);self.router=torch.nn.Sequential(torch.nn.Linear(16,12),torch.nn.Tanh(),torch.nn.Linear(12,3))
 def forward(self,x):
  e=torch.cat([self.base.expand(len(x),1),self.g(x[:,:8]),self.x(x)],dim=1);return (e*torch.softmax(self.router(x),dim=1)).sum(dim=1)
class PayoffNet(torch.nn.Module):
 def __init__(self,name):super().__init__();self.net=torch.nn.Linear(16,1) if name=='linear' else torch.nn.Sequential(torch.nn.Linear(16,12),torch.nn.Tanh(),torch.nn.Linear(12,1))
 def forward(self,x):return self.net(x).squeeze(-1)
def model(name):return PayoffMoE() if name=='moe' else PayoffNet(name)
FOLDS=[('2025-07-01','2025-10-01'),('2025-10-01','2026-01-01'),('2026-01-01','2026-04-01'),('2026-04-01','2026-07-01')]
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',default='runs/payoff');p.add_argument('--resume',action='store_true');p.add_argument('--epochs',type=int,default=20);p.add_argument('--patience',type=int,default=4);p.add_argument('--folds',default='');p.add_argument('--seeds',default='11,23,37');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True);labels=Path('runs/no_stop/sampled_labels.parquet');torch.set_num_threads(2)
 d,_=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));labs=pd.read_parquet(labels);t=d.t.to_numpy('int64');assert np.array_equal(t,labs.t.to_numpy('int64'));x,v=features(d,336);mask,_=fold_mask(d,x,v);eligible=mask&np.isfinite(x).all(1);known=labs.status.isin(['target_fill','target_slipped','expiry']).to_numpy();y=labs.pnl_usdt.to_numpy(float);assert np.isfinite(y[known]).all();target_time=t+62*STEP;sha=hashlib.sha256(labels.read_bytes()).hexdigest();commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();print('phase=payoff_training',flush=True)
 for start,stop in FOLDS:
  if a.folds and start not in a.folds.split(','):continue
  inner=(pd.Timestamp(start,tz='UTC')-pd.Timedelta(days=30)).strftime('%Y-%m-%d');tr,va,ev=split_masks(t,target_time,eligible,inner,start,stop);ii=np.flatnonzero(tr&known);vv=np.flatnonzero(va&known);ee=np.flatnonzero(ev);print(json.dumps({'fold':start,'train_known':len(ii),'validation_known':len(vv),'evaluation':len(ee)}),flush=True);mean=x[ii].mean(0);std=x[ii].std(0);std[std<1e-6]=1;ymean=float(y[ii].mean());ystd=float(y[ii].std());xt=torch.tensor(np.clip((x-mean)/std,-20,20));yt=torch.tensor(np.where(known,(y-ymean)/ystd,0),dtype=torch.float32)
  for seed in map(int,a.seeds.split(',')):
   for name in ('linear','nonlinear','moe'):
    selection=out/f'{start}_{seed}_{name}_selection.json';forecast=out/f'{start}_{seed}_{name}_forecasts.parquet'
    if a.resume and selection.exists() and forecast.exists():print('reuse',selection.name,flush=True);continue
    for lr in (.001,.005):
     tag=f'{start}_{seed}_{name}_{lr}';latest=out/(tag+'_latest.pt');bestfile=out/(tag+'_best.pt');random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);net=model(name);opt=torch.optim.Adam(net.parameters(),lr=lr);begin=0;best=float('inf');best_epoch=0;stale=0;curve=[]
     if a.resume and latest.exists():
      c=torch.load(latest,map_location='cpu',weights_only=False)
      if c['labels_sha256']!=sha or c['epochs_limit']!=a.epochs or c['patience']!=a.patience:raise ValueError('resume configuration or labels differ')
      net.load_state_dict(c['model']);opt.load_state_dict(c['optimizer']);begin=c['epoch'];best=c['best'];best_epoch=c['best_epoch'];stale=c['stale'];curve=c['curve'];np.random.set_state(c['numpy_rng']);random.setstate(c['python_rng']);torch.set_rng_state(c['torch_rng'])
     for epoch in range(begin+1,a.epochs+1):
      if stale>=a.patience:break
      net.train();order=np.random.permutation(ii)
      for batch in np.array_split(order,max(1,int(np.ceil(len(order)/8192)))):
       opt.zero_grad();loss=torch.nn.functional.mse_loss(net(xt[batch]),yt[batch]);loss.backward();opt.step()
      net.eval()
      with torch.no_grad():pred=net(xt[vv]).numpy()*ystd+ymean;score=float(np.mean((pred-y[vv])**2))
      improved=score<best-1e-6
      if improved:best=score;best_epoch=epoch;stale=0
      else:stale+=1
      curve.append({'epoch':epoch,'validation_mse':score});ck={'model':net.state_dict(),'optimizer':opt.state_dict(),'scheduler':None,'epoch':epoch,'best':best,'best_epoch':best_epoch,'stale':stale,'curve':curve,'mean':mean,'std':std,'ymean':ymean,'ystd':ystd,'fold':start,'seed':seed,'name':name,'lr':lr,'numpy_rng':np.random.get_state(),'python_rng':random.getstate(),'torch_rng':torch.get_rng_state(),'labels_sha256':sha,'epochs_limit':a.epochs,'patience':a.patience,'git_commit':commit};atomic_save(ck,latest)
      if improved:atomic_save(ck,bestfile)
      print(json.dumps({'fold':start,'seed':seed,'model':name,'lr':lr,'epoch':epoch,'validation_mse':score,'best_epoch':best_epoch}),flush=True)
    opts=[torch.load(out/f'{start}_{seed}_{name}_{lr}_best.pt',map_location='cpu',weights_only=False) for lr in (.001,.005)];c=min(opts,key=lambda z:z['best']);net=model(name);net.load_state_dict(c['model']);net.eval()
    with torch.no_grad():pe=net(xt[ee]).numpy()*ystd+ymean
    pd.DataFrame({'t':t[ee],'predicted_pnl':pe}).to_parquet(forecast,index=False);selection.write_text(json.dumps({'fold':start,'seed':seed,'model':name,'n':len(ee),'lr':c['lr'],'selected_epoch':c['best_epoch'],'validation_mse':c['best'],'rule':'predicted net P&L > 0 USDT'},indent=2));print('completed',start,seed,name,flush=True)
 print('phase=payoff_training_complete',flush=True)
if __name__=='__main__':main()
