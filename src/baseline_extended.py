"""Resumable, nested historical baseline comparison; no July/August inputs."""
import argparse,hashlib,json,random,subprocess
from pathlib import Path
from argparse import Namespace
import numpy as np,pandas as pd,torch
from study import load,features,MoE,STEP
from midpoint_analysis import fold_mask

class Nonlinear(torch.nn.Module):
 def __init__(self):super().__init__();self.net=torch.nn.Sequential(torch.nn.Linear(16,12),torch.nn.Tanh(),torch.nn.Linear(12,1))
 def forward(self,x):return self.net(x)
def model(name):return torch.nn.Linear(16,1) if name=='linear' else Nonlinear() if name=='nonlinear' else MoE(16,8,True)
def atomic_save(obj,path):
 tmp=path.with_suffix('.tmp');torch.save(obj,tmp);tmp.replace(path)
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',default='runs/historical_baseline');p.add_argument('--epochs',type=int,default=20);p.add_argument('--patience',type=int,default=4);p.add_argument('--resume',action='store_true');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True);torch.set_num_threads(2)
 print('phase=data_validation',flush=True);d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));t=d.t.to_numpy('int64');x,v=features(d,336);mask,actual=fold_mask(d,x,v);y=(actual-d.mid.to_numpy(float)).astype('float32');folds=[('2025-07-01','2025-10-01'),('2025-10-01','2026-01-01'),('2026-01-01','2026-04-01'),('2026-04-01','2026-07-01')];manifest=hashlib.sha256(json.dumps([(p[0].name,p[0].stat().st_size,p[1].name,p[1].stat().st_size,p[2].name,p[2].stat().st_size) for p in paths],sort_keys=True).encode()).hexdigest()
 try:commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
 except Exception:commit='unknown'
 print('phase=baseline_training',flush=True)
 for start,stop in folds:
  lo=pd.Timestamp(start,tz='UTC');hi=pd.Timestamp(stop,tz='UTC');inner=lo-pd.Timedelta(days=30);us=lambda x:int(x.value//1000);ii=np.flatnonzero(mask&(t<us(inner))&(t+2*STEP<us(inner)));vv=np.flatnonzero(mask&(t>=us(inner))&(t<us(lo))&(t+2*STEP<us(lo)));ee=np.flatnonzero(mask&(t>=us(lo))&(t<us(hi))&(t+2*STEP<us(hi)));mean=x[ii].mean(0);std=x[ii].std(0);std[std<1e-6]=1;xt=torch.tensor(np.clip((x-mean)/std,-20,20));yt=torch.tensor(y);print(json.dumps({'fold':start,'train':len(ii),'validation':len(vv),'evaluation':len(ee)}),flush=True)
  for seed in (11,23,37):
   for name in ('linear','nonlinear','moe'):
    for lr in (.001,.005):
     tag=f'{start}_{seed}_{name}_{lr}';latest=out/(tag+'_latest.pt');bestfile=out/(tag+'_best.pt');random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);net=model(name);opt=torch.optim.Adam(net.parameters(),lr=lr);begin=0;best=float('inf');best_epoch=0;stale=0;curve=[]
     if a.resume and latest.exists():
      c=torch.load(latest,map_location='cpu',weights_only=False)
      if c['manifest']!=manifest or c['config']['epochs']!=a.epochs or c['config']['patience']!=a.patience:raise ValueError('resume configuration or input manifest mismatch')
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
      curve.append({'epoch':epoch,'validation_mae':score});ck={'model':net.state_dict(),'optimizer':opt.state_dict(),'scheduler':None,'epoch':epoch,'best':best,'best_epoch':best_epoch,'stale':stale,'curve':curve,'mean':mean,'std':std,'fold':start,'seed':seed,'name':name,'lr':lr,'numpy_rng':np.random.get_state(),'python_rng':random.getstate(),'torch_rng':torch.get_rng_state(),'manifest':manifest,'config':vars(a),'git_commit':commit}
      atomic_save(ck,latest)
      if improved:atomic_save(ck,bestfile)
      print(json.dumps({'fold':start,'seed':seed,'model':name,'lr':lr,'epoch':epoch,'validation_mae':score,'best_epoch':best_epoch,'stale':stale}),flush=True)
    files=[out/f'{start}_{seed}_{name}_{lr}_best.pt' for lr in (.001,.005)];candidates=[torch.load(f,map_location='cpu',weights_only=False) for f in files];chosen=min(candidates,key=lambda c:c['best']);net=model(name);net.load_state_dict(chosen['model']);net.eval()
    with torch.no_grad():pred=net(xt[ee]).reshape(-1).numpy()
    frame=pd.DataFrame({'t':t[ee],'actual_change':y[ee],'prediction_change':pred});frame.to_parquet(out/f'{start}_{seed}_{name}_forecasts.parquet',index=False);(out/f'{start}_{seed}_{name}_selection.json').write_text(json.dumps({'fold':start,'seed':seed,'model':name,'lr':chosen['lr'],'selected_epoch':chosen['best_epoch'],'validation_mae':chosen['best'],'n':len(ee),'mae':float(np.mean(abs(y[ee]-pred))),'persistence_mae':float(np.mean(abs(y[ee]))),'manifest':manifest},indent=2))
 print('phase=baseline_complete',flush=True)
if __name__=='__main__':main()
