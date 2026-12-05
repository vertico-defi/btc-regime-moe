"""Binary probability models for sampled 30m no-stop confirmed target exits."""
import argparse,hashlib,json,random,subprocess
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd,torch
from study import load,features,STEP
from midpoint_analysis import fold_mask
from historical_targets import split_masks
from baseline_extended import atomic_save

class BinaryMoE(torch.nn.Module):
 def __init__(self):super().__init__();self.base=torch.nn.Parameter(torch.zeros(2));self.g=torch.nn.Linear(8,2);self.x=torch.nn.Linear(16,2);self.router=torch.nn.Sequential(torch.nn.Linear(16,12),torch.nn.Tanh(),torch.nn.Linear(12,3))
 def forward(self,x):
  e=torch.stack([self.base.expand(len(x),-1),self.g(x[:,:8]),self.x(x)],dim=1);return torch.logsumexp(torch.log_softmax(e,dim=2)+torch.log_softmax(self.router(x),dim=1).unsqueeze(2),dim=1)
class BinaryNet(torch.nn.Module):
 def __init__(self,name):super().__init__();self.name=name;self.net=torch.nn.Linear(1,2) if name=='volatility' else torch.nn.Sequential(torch.nn.Linear(16,12),torch.nn.Tanh(),torch.nn.Linear(12,2))
 def forward(self,x):return torch.log_softmax(self.net(x[:,7:8] if self.name=='volatility' else x),dim=1)
def model(name):return BinaryMoE() if name=='moe' else BinaryNet(name)

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',default='runs/no_stop');p.add_argument('--resume',action='store_true');p.add_argument('--epochs',type=int,default=20);p.add_argument('--patience',type=int,default=4);p.add_argument('--folds',default='');p.add_argument('--seeds',default='11,23,37');a=p.parse_args();out=Path(a.out);labels=out/'sampled_labels.parquet'
 if not labels.exists():raise FileNotFoundError('generate sampled labels first')
 torch.set_num_threads(2);d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));labs=pd.read_parquet(labels);assert np.array_equal(d.t.to_numpy('int64'),labs.t.to_numpy('int64'));t=d.t.to_numpy('int64');x,v=features(d,336);mask,_=fold_mask(d,x,v);input_ok=mask&np.isfinite(x).all(1);known=labs.status.isin(['target_fill','target_slipped','expiry']).to_numpy();target=labs.status.eq('target_fill').to_numpy('int64');target_time=t+62*STEP;sha=hashlib.sha256(labels.read_bytes()).hexdigest()
 try:commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
 except Exception:commit='unknown'
 folds=[('2025-07-01','2025-10-01'),('2025-10-01','2026-01-01'),('2026-01-01','2026-04-01'),('2026-04-01','2026-07-01')];print('phase=no_stop_training',flush=True)
 for start,stop in folds:
  if a.folds and start not in a.folds.split(','):continue
  inner=(pd.Timestamp(start,tz='UTC')-pd.Timedelta(days=30)).strftime('%Y-%m-%d');tr,va,ev=split_masks(t,target_time,input_ok,inner,start,stop);ii=np.flatnonzero(tr&known);vv=np.flatnonzero(va&known);vs=np.flatnonzero(va);ee=np.flatnonzero(ev);print(json.dumps({'fold':start,'train_known':len(ii),'validation_known':len(vv),'validation_all':len(vs),'evaluation_all':len(ee),'evaluation_known':int(known[ee].sum())}),flush=True);mean=x[ii].mean(0);std=x[ii].std(0);std[std<1e-6]=1;xt=torch.tensor(np.clip((x-mean)/std,-20,20));yt=torch.tensor(target)
  for seed in map(int,a.seeds.split(',')):
   for name in ('volatility','nonlinear','moe'):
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
       opt.zero_grad();loss=torch.nn.functional.nll_loss(net(xt[batch]),yt[batch]);loss.backward();opt.step()
      net.eval()
      with torch.no_grad():pv=net(xt[vv]).exp().numpy()[:,1];score=float(np.mean((pv-target[vv])**2))
      improved=score<best-1e-6
      if improved:best=score;best_epoch=epoch;stale=0
      else:stale+=1
      curve.append({'epoch':epoch,'validation_brier':score});ck={'model':net.state_dict(),'optimizer':opt.state_dict(),'scheduler':None,'epoch':epoch,'best':best,'best_epoch':best_epoch,'stale':stale,'curve':curve,'mean':mean,'std':std,'fold':start,'seed':seed,'name':name,'lr':lr,'numpy_rng':np.random.get_state(),'python_rng':random.getstate(),'torch_rng':torch.get_rng_state(),'labels_sha256':sha,'epochs_limit':a.epochs,'patience':a.patience,'git_commit':commit};atomic_save(ck,latest)
      if improved:atomic_save(ck,bestfile)
      print(json.dumps({'fold':start,'seed':seed,'model':name,'lr':lr,'epoch':epoch,'validation_brier':score,'best_epoch':best_epoch}),flush=True)
    opts=[torch.load(out/f'{start}_{seed}_{name}_{lr}_best.pt',map_location='cpu',weights_only=False) for lr in (.001,.005)];c=min(opts,key=lambda z:z['best']);net=model(name);net.load_state_dict(c['model']);net.eval()
    with torch.no_grad():pv=net(xt[vs]).exp().numpy()[:,1];pe=net(xt[ee]).exp().numpy()[:,1]
    threshold=float(np.quantile(pv,.95));f=pd.DataFrame({'t':t[ee],'status':labs.status.to_numpy()[ee],'pnl_usdt':labs.pnl_usdt.to_numpy()[ee],'p_target_fill':pe});f.to_parquet(out/f'{start}_{seed}_{name}_forecasts.parquet',index=False);known_eval=known[ee];(out/f'{start}_{seed}_{name}_selection.json').write_text(json.dumps({'fold':start,'seed':seed,'model':name,'n':len(ee),'known':int(known_eval.sum()),'threshold':threshold,'lr':c['lr'],'selected_epoch':c['best_epoch'],'validation_brier':c['best'],'evaluation_brier_known':float(np.mean((pe[known_eval]-target[ee][known_eval])**2))},indent=2))
 print('phase=no_stop_training_complete',flush=True)
if __name__=='__main__':main()
