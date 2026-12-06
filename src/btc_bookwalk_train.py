"""Matched-origin two-expert forecast study, 18 inputs versus 18+four book walks."""
import argparse,hashlib,json,random,subprocess
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd,torch
from study import load,features,STEP
from midpoint_analysis import fold_mask
from historical_targets import midpoint_target,split_masks
from baseline_extended import atomic_save
from neural_experts import model

FOLDS=[('2025-07-01','2025-10-01'),('2025-10-01','2026-01-01'),('2026-01-01','2026-04-01'),('2026-04-01','2026-07-01')]
COSTS=['gate_ask_cost_bps','gate_bid_cost_bps','okx_ask_cost_bps','okx_bid_cost_bps']
class TwoExtended(torch.nn.Module):
 def __init__(self):
  super().__init__();self.g=torch.nn.Sequential(torch.nn.Linear(11,8),torch.nn.Tanh(),torch.nn.Linear(8,1));self.x=torch.nn.Sequential(torch.nn.Linear(22,8),torch.nn.Tanh(),torch.nn.Linear(8,1));self.router=torch.nn.Sequential(torch.nn.Linear(22,12),torch.nn.Tanh(),torch.nn.Linear(12,3))
 def forward(self,x):
  gate=torch.cat((x[:,:9],x[:,18:20]),dim=1);experts=torch.cat((torch.zeros_like(x[:,:1]),self.g(gate),self.x(x)),dim=1);return (experts*self.router(x).softmax(1)).sum(1,keepdim=True)
def create(name):return model('two') if name=='base' else TwoExtended()
def sha(paths):
 h=hashlib.sha256()
 for p in paths:
  h.update(str(p).encode());
  with p.open('rb') as f:
   for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',default='runs/btc_bookwalk');p.add_argument('--resume',action='store_true');p.add_argument('--epochs',type=int,default=20);p.add_argument('--patience',type=int,default=4);p.add_argument('--folds',default='');p.add_argument('--seeds',default='11,23,37');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True);torch.set_num_threads(1);print('phase=data_validation',flush=True)
 d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));depth_paths=[Path('runs/historical_depth')/p[0].name for p in paths];dep=pd.concat([pd.read_parquet(p,columns=['t']+[f'{v}_depth{i}' for v in ('gate','okx') for i in range(3)]) for p in depth_paths],ignore_index=True);d=d.merge(dep,on='t',how='left',validate='one_to_one');direction=[Path('runs/trade_direction')/p[0].name for p in paths];flow=pd.concat([pd.read_parquet(p) for p in direction],ignore_index=True);d=d.merge(flow,on='t',how='left',validate='one_to_one');t=d.t.to_numpy('int64');x,v=features(d,336);mask,_=fold_mask(d,x,v);dep=d[[f'{venue}_depth{i}' for venue in ('gate','okx') for i in range(3)]].to_numpy('float32');past=np.r_[False,np.isfinite(x[:-1,8:]).all(1)&np.isfinite(dep[:-1,3:]).all(1)];actual,ok=midpoint_target(t,d.mid.to_numpy(float),d.gvalid.fillna(False),2);y=(actual-d.mid.to_numpy(float)).astype('float32');gd=d.gate_direction.to_numpy('float32');od=d.okx_direction.to_numpy('float32');prior=np.r_[False,(np.diff(t)==STEP)&np.isfinite(od[:-1])];baseeligible=mask&np.isfinite(dep).all(1)&past&ok&np.isfinite(gd)&np.isfinite(od)&prior;base=np.column_stack([x[:,:8],gd,x[:,8:],od]);yt=torch.tensor(y);commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
 for start,stop in FOLDS:
  if a.folds and start not in a.folds.split(','):continue
  costpaths=[Path('runs/liquidity_eth/folds_top20')/start/p[0].name for p in paths];book=pd.concat([pd.read_parquet(p,columns=['t']+COSTS) for p in costpaths],ignore_index=True);assert book.t.is_unique;pos=book.set_index('t').reindex(t);cost=pos[COSTS].to_numpy('float32');eligible=baseeligible&np.isfinite(cost).all(1);inner=(pd.Timestamp(start,tz='UTC')-pd.Timedelta(days=30)).strftime('%Y-%m-%d');tr,va,ev=split_masks(t,t+2*STEP,eligible,inner,start,stop);_,_,evbase=split_masks(t,t+2*STEP,baseeligible,inner,start,stop);ii=np.flatnonzero(tr);vv=np.flatnonzero(va);ee=np.flatnonzero(ev);print(json.dumps({'phase':'fold_eligibility','fold':start,'train':len(ii),'validation':len(vv),'evaluation':len(ee),'evaluation_before_bookwalk':int(evbase.sum()),'evaluation_complete_pct':100*len(ee)/evbase.sum()}),flush=True)
  if min(len(ii),len(vv),len(ee))<1000:
   print(json.dumps({'phase':'fold_skipped_insufficient_matched_origins','fold':start,'train':len(ii),'validation':len(vv),'evaluation':len(ee)}),flush=True);continue
  manifest=sha(direction+costpaths);z22=np.column_stack([base,cost]);
  for name,z in [('base',base),('bookwalk',z22)]:
   mean=z[ii].mean(0);std=z[ii].std(0);std[std<1e-6]=1;xt=torch.tensor(np.nan_to_num(np.clip((z-mean)/std,-20,20)))
   for seed in map(int,a.seeds.split(',')):
    prefix=f'{start}_{seed}_{name}';sel=out/(prefix+'_selection.json');forecast=out/(prefix+'_forecasts.parquet')
    if a.resume and sel.exists() and forecast.exists():
     saved=json.loads(sel.read_text());assert saved['manifest']==manifest;print('reuse',prefix,flush=True);continue
    for lr in (.001,.005):
     tag=f'{prefix}_{lr}';latest=out/(tag+'_latest.pt');bestfile=out/(tag+'_best.pt');random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);net=create(name);opt=torch.optim.Adam(net.parameters(),lr=lr);begin=0;best=float('inf');best_epoch=0;stale=0;curve=[]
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
      curve.append({'epoch':epoch,'validation_mae':score});ck={'model':net.state_dict(),'optimizer':opt.state_dict(),'scheduler':None,'epoch':epoch,'best':best,'best_epoch':best_epoch,'stale':stale,'curve':curve,'mean':mean,'std':std,'fold':start,'seed':seed,'name':name,'lr':lr,'numpy_rng':np.random.get_state(),'python_rng':random.getstate(),'torch_rng':torch.get_rng_state(),'manifest':manifest,'epochs_limit':a.epochs,'patience':a.patience,'git_commit':commit};atomic_save(ck,latest)
      if improved:atomic_save(ck,bestfile)
      print(json.dumps({'phase':'train','fold':start,'seed':seed,'model':name,'lr':lr,'epoch':epoch,'validation_mae':score}),flush=True)
    opts=[torch.load(out/f'{prefix}_{lr}_best.pt',map_location='cpu',weights_only=False) for lr in (.001,.005)];c=min(opts,key=lambda z:z['best']);net=create(name);net.load_state_dict(c['model']);net.eval()
    with torch.no_grad():pred=net(xt[ee]).reshape(-1).numpy()
    pd.DataFrame({'t':t[ee],'actual_change':y[ee],'prediction_change':pred}).to_parquet(forecast,index=False);sel.write_text(json.dumps({'fold':start,'seed':seed,'model':name,'lr':c['lr'],'selected_epoch':c['best_epoch'],'validation_mae':c['best'],'n':len(ee),'manifest':manifest,'train':len(ii),'validation':len(vv),'evaluation_base':int(evbase.sum())},indent=2));print('completed',prefix,flush=True)
 print('phase=training_complete',flush=True)
if __name__=='__main__':main()
