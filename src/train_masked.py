"""50/50 current/prior OKX stress training; original published runs are read-only."""
import argparse,hashlib,json,random,subprocess
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd,torch
from study import load,features,MoE,STEP
from midpoint_analysis import fold_mask
from historical_targets import midpoint_target,split_masks
from baseline_extended import atomic_save
from masked_moe import MaskedMoE

def network(name):
 if name=='masked_moe':return MaskedMoE()
 if name=='gate_only':return torch.nn.Sequential(torch.nn.Linear(8,12),torch.nn.Tanh(),torch.nn.Linear(12,1))
 if name=='nonlinear':return torch.nn.Sequential(torch.nn.Linear(17,12),torch.nn.Tanh(),torch.nn.Linear(12,1))
 return MoE(17,8,True)

def make_delayed(x,d,t):
 z=x.copy();z[1:,8:]=x[:-1,8:];z[1:,8]=d.omid.to_numpy()[0:-1]-d.mid.to_numpy()[1:];z[1:,13]=(t[1:]-d.obook_us.to_numpy()[:-1])/1e6;z[0,8:]=np.nan;return z

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',default='runs/masked_stress');p.add_argument('--resume',action='store_true');p.add_argument('--epochs',type=int,default=20);p.add_argument('--patience',type=int,default=4);p.add_argument('--folds',default='');p.add_argument('--seeds',default='11,23,37');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True);torch.set_num_threads(2)
 d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));depth_paths=[Path('runs/historical_depth')/p[0].name for p in paths];dep=pd.concat([pd.read_parquet(p,columns=['t']+[f'{v}_depth{i}' for v in ('gate','okx') for i in range(3)]) for p in depth_paths],ignore_index=True);d=d.merge(dep,on='t',how='left',validate='one_to_one',sort=False);t=d.t.to_numpy('int64');x,valid=features(d,336);mask,_=fold_mask(d,x,valid);depth=d[[f'{v}_depth{i}' for v in ('gate','okx') for i in range(3)]].to_numpy('float32');past=np.r_[False,np.isfinite(x[:-1,8:]).all(1)&np.isfinite(depth[:-1,3:]).all(1)];eligible=mask&np.isfinite(depth).all(1)&past;actual,target_ok=midpoint_target(t,d.mid.to_numpy(float),d.gvalid.fillna(False),2);eligible &=target_ok;y=(actual-d.mid.to_numpy(float)).astype('float32');xd=make_delayed(x,d,t);eligible &= np.isfinite(x).all(1)&np.isfinite(xd).all(1)
 manifest=hashlib.sha256(json.dumps([(p[0].name,p[0].stat().st_size,p[1].name,p[1].stat().st_size,p[2].name,p[2].stat().st_size,q.stat().st_size) for p,q in zip(paths,depth_paths)],sort_keys=True).encode()).hexdigest()
 try:commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
 except Exception:commit='unknown'
 folds=[('2025-07-01','2025-10-01'),('2025-10-01','2026-01-01'),('2026-01-01','2026-04-01'),('2026-04-01','2026-07-01')];print('phase=masked_stress_training',flush=True)
 for fold_idx,(start,stop) in enumerate(folds):
  if a.folds and start not in a.folds.split(','):continue
  inner=(pd.Timestamp(start,tz='UTC')-pd.Timedelta(days=30)).strftime('%Y-%m-%d');tr,va,ev=split_masks(t,t+2*STEP,eligible,inner,start,stop);ii=np.flatnonzero(tr);vv=np.flatnonzero(va);ee=np.flatnonzero(ev);print(json.dumps({'fold':start,'train':len(ii),'validation':len(vv),'evaluation':len(ee)}),flush=True)
  for seed in map(int,a.seeds.split(',')):
   ref=pd.read_parquet(f'runs/historical_extensions/h2_{start}_{seed}_basic_moe_forecasts.parquet',columns=['t','actual_change']);assert np.array_equal(ref.t.to_numpy(),t[ee]) and np.array_equal(ref.actual_change.to_numpy(),y[ee])
   # Equal-weight moments from training inputs only; indicator is appended unscaled.
   mean=(x[ii].mean(0)+xd[ii].mean(0))/2;var=((x[ii]-mean)**2).mean(0)/2+((xd[ii]-mean)**2).mean(0)/2;std=np.sqrt(var);std[std<1e-6]=1;xc=np.clip((x-mean)/std,-20,20).astype('float32');xs=np.clip((xd-mean)/std,-20,20).astype('float32');xc=np.column_stack([xc,np.zeros(len(x),dtype='float32')]);xs=np.column_stack([xs,np.ones(len(x),dtype='float32')]);tc=torch.tensor(xc);td=torch.tensor(xs);yt=torch.tensor(y)
   # Fixed 50/50 validation assignment; both stress models see the same rows.
   vrng=np.random.default_rng(900000+fold_idx*1000+seed);vdelay=vrng.random(len(vv))<.5;tv=tc[vv].clone();tv[vdelay]=td[vv[vdelay]]
   for name in ('masked_moe',):
    for lr in (.001,.005):
     tag=f'{start}_{seed}_{name}_{lr}';latest=out/(tag+'_latest.pt');bestfile=out/(tag+'_best.pt');random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);net=network(name);opt=torch.optim.Adam(net.parameters(),lr=lr);begin=0;best=float('inf');best_epoch=0;stale=0;curve=[]
     if a.resume and latest.exists():
      c=torch.load(latest,map_location='cpu',weights_only=False)
      if c['manifest']!=manifest or c['epochs_limit']!=a.epochs or c['patience']!=a.patience:raise ValueError('resume configuration mismatch')
      net.load_state_dict(c['model']);opt.load_state_dict(c['optimizer']);begin=c['epoch'];best=c['best'];best_epoch=c['best_epoch'];stale=c['stale'];curve=c['curve'];torch.set_rng_state(c['torch_rng'])
     for epoch in range(begin+1,a.epochs+1):
      if stale>=a.patience:break
      # Independent generator means identical ordering and timing draws for both models and learning rates.
      gen=np.random.default_rng(1000000+fold_idx*100000+seed*100+epoch);order=gen.permutation(ii);is_delayed=gen.random(len(order))<.5;net.train()
      for inds in np.array_split(np.arange(len(order)),max(1,int(np.ceil(len(order)/8192)))):
       ids=order[inds];batch=tc[ids].clone();flags=is_delayed[inds];batch[flags]=td[ids[flags]];batch=batch[:,:8] if name=='gate_only' else batch;opt.zero_grad();loss=(net(batch).reshape(-1)-yt[ids]).abs().mean();loss.backward();opt.step()
      net.eval()
      with torch.no_grad():score=float((net(tv[:,:8] if name=='gate_only' else tv).reshape(-1)-yt[vv]).abs().mean())
      improved=score<best-1e-6
      if improved:best=score;best_epoch=epoch;stale=0
      else:stale+=1
      curve.append({'epoch':epoch,'validation_mae':score});ck={'model':net.state_dict(),'optimizer':opt.state_dict(),'scheduler':None,'epoch':epoch,'best':best,'best_epoch':best_epoch,'stale':stale,'curve':curve,'mean':mean,'std':std,'fold':start,'seed':seed,'name':name,'lr':lr,'torch_rng':torch.get_rng_state(),'manifest':manifest,'epochs_limit':a.epochs,'patience':a.patience,'git_commit':commit,'delay_draw_rule':'independent generator keyed by fold, seed, epoch; 50/50 Bernoulli; shared across models and learning rates','timing_indicator':'0 current, 1 one-bar delayed'};atomic_save(ck,latest)
      if improved:atomic_save(ck,bestfile)
      print(json.dumps({'fold':start,'seed':seed,'model':name,'lr':lr,'epoch':epoch,'validation_mae':score,'best_epoch':best_epoch}),flush=True)
    opts=[torch.load(out/f'{start}_{seed}_{name}_{lr}_best.pt',map_location='cpu',weights_only=False) for lr in (.001,.005)];c=min(opts,key=lambda z:z['best']);net=network(name);net.load_state_dict(c['model']);net.eval()
    with torch.no_grad():pc=net(tc[ee,:8] if name=='gate_only' else tc[ee]).reshape(-1).numpy();ps=net(td[ee,:8] if name=='gate_only' else td[ee]).reshape(-1).numpy()
    pd.DataFrame({'t':t[ee],'actual_change':y[ee],'current_prediction':pc,'delayed_prediction':ps}).to_parquet(out/f'{start}_{seed}_{name}_forecasts.parquet',index=False);(out/f'{start}_{seed}_{name}_selection.json').write_text(json.dumps({'fold':start,'seed':seed,'model':name,'n':len(ee),'lr':c['lr'],'selected_epoch':c['best_epoch'],'validation_mae':c['best'],'current_mae':float(np.mean(abs(y[ee]-pc))),'delayed_mae':float(np.mean(abs(y[ee]-ps))),'persistence_mae':float(np.mean(abs(y[ee])))},indent=2))
 print('phase=masked_stress_complete',flush=True)
if __name__=='__main__':main()
