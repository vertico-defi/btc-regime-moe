"""Three-way 15m sampled-trigger probability models on chronological folds."""
import argparse,hashlib,json,random,subprocess
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd,torch
from study import load,features,STEP
from midpoint_analysis import fold_mask
from historical_targets import split_masks
from baseline_extended import atomic_save

class ProbabilityMoE(torch.nn.Module):
 def __init__(self):
  super().__init__();self.base=torch.nn.Parameter(torch.zeros(3));self.gate_expert=torch.nn.Linear(8,3);self.cross_expert=torch.nn.Linear(16,3);self.router=torch.nn.Sequential(torch.nn.Linear(16,12),torch.nn.Tanh(),torch.nn.Linear(12,3))
 def forward(self,x):
  e=torch.stack([self.base.expand(len(x),-1),self.gate_expert(x[:,:8]),self.cross_expert(x)],dim=1);return torch.logsumexp(torch.log_softmax(e,dim=2)+torch.log_softmax(self.router(x),dim=1).unsqueeze(2),dim=1)
class ProbabilityNet(torch.nn.Module):
 def __init__(self,name):
  super().__init__();self.name=name;self.net=torch.nn.Linear(1,3) if name=='volatility' else torch.nn.Sequential(torch.nn.Linear(16,12),torch.nn.Tanh(),torch.nn.Linear(12,3))
 def forward(self,x):return torch.log_softmax(self.net(x[:,7:8] if self.name=='volatility' else x),dim=1)
def model(name):return ProbabilityMoE() if name=='moe' else ProbabilityNet(name)
def brier(prob,truth):
 return float(np.mean(np.sum((prob-np.eye(3)[truth])**2,axis=1)))

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',default='runs/opportunity_v2');p.add_argument('--resume',action='store_true');p.add_argument('--epochs',type=int,default=20);p.add_argument('--patience',type=int,default=4);p.add_argument('--folds',default='');p.add_argument('--seeds',default='11,23,37');a=p.parse_args();out=Path(a.out);labels=out/'grid_labels.parquet'
 if not labels.exists():raise FileNotFoundError('generate grid labels first')
 torch.set_num_threads(2);d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));labs=pd.read_parquet(labels);assert np.array_equal(d.t.to_numpy('int64'),labs.t.to_numpy('int64'));t=d.t.to_numpy('int64');x,v=features(d,336);mask,_=fold_mask(d,x,v);truth=labs.label.to_numpy('int64');eligible=mask&(truth>=0)&np.isfinite(x).all(1);target_time=t+31*STEP;sha=hashlib.sha256(labels.read_bytes()).hexdigest()
 try:commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
 except Exception:commit='unknown'
 folds=[('2025-07-01','2025-10-01'),('2025-10-01','2026-01-01'),('2026-01-01','2026-04-01'),('2026-04-01','2026-07-01')];print('phase=opportunity_training',flush=True)
 for start,stop in folds:
  if a.folds and start not in a.folds.split(','):continue
  inner=(pd.Timestamp(start,tz='UTC')-pd.Timedelta(days=30)).strftime('%Y-%m-%d');tr,va,ev=split_masks(t,target_time,eligible,inner,start,stop);ii=np.flatnonzero(tr);vv=np.flatnonzero(va);ee=np.flatnonzero(ev);print(json.dumps({'fold':start,'train':len(ii),'validation':len(vv),'evaluation':len(ee)}),flush=True);mean=x[ii].mean(0);std=x[ii].std(0);std[std<1e-6]=1;xt=torch.tensor(np.clip((x-mean)/std,-20,20));yt=torch.tensor(np.maximum(truth,0));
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
      with torch.no_grad():prob=net(xt[vv]).exp().numpy();score=brier(prob,truth[vv])
      improved=score<best-1e-6
      if improved:best=score;best_epoch=epoch;stale=0
      else:stale+=1
      curve.append({'epoch':epoch,'validation_multiclass_brier':score});ck={'model':net.state_dict(),'optimizer':opt.state_dict(),'scheduler':None,'epoch':epoch,'best':best,'best_epoch':best_epoch,'stale':stale,'curve':curve,'mean':mean,'std':std,'fold':start,'seed':seed,'name':name,'lr':lr,'numpy_rng':np.random.get_state(),'python_rng':random.getstate(),'torch_rng':torch.get_rng_state(),'labels_sha256':sha,'epochs_limit':a.epochs,'patience':a.patience,'git_commit':commit};atomic_save(ck,latest)
      if improved:atomic_save(ck,bestfile)
      print(json.dumps({'fold':start,'seed':seed,'model':name,'lr':lr,'epoch':epoch,'validation_multiclass_brier':score,'best_epoch':best_epoch}),flush=True)
    opts=[torch.load(out/f'{start}_{seed}_{name}_{lr}_best.pt',map_location='cpu',weights_only=False) for lr in (.001,.005)];c=min(opts,key=lambda z:z['best']);net=model(name);net.load_state_dict(c['model']);net.eval()
    with torch.no_grad():pv=net(xt[vv]).exp().numpy();pe=net(xt[ee]).exp().numpy()
    threshold=float(np.quantile(pv[:,0],.95));f=pd.DataFrame({'t':t[ee],'label':truth[ee],'p_target':pe[:,0],'p_loss':pe[:,1],'p_timeout':pe[:,2],'worst_net':labs.worst_net.to_numpy()[ee]});f.to_parquet(out/f'{start}_{seed}_{name}_forecasts.parquet',index=False);(out/f'{start}_{seed}_{name}_selection.json').write_text(json.dumps({'fold':start,'seed':seed,'model':name,'n':len(ee),'threshold':threshold,'lr':c['lr'],'selected_epoch':c['best_epoch'],'validation_multiclass_brier':c['best'],'evaluation_multiclass_brier':brier(pe,truth[ee]),'evaluation_target_brier':float(np.mean((pe[:,0]-(truth[ee]==0))**2))},indent=2))
 print('phase=opportunity_training_complete',flush=True)
if __name__=='__main__':main()
