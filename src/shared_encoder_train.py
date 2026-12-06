"""Matched shared-encoder one-head versus two-head experiment."""
import argparse,hashlib,json,random,subprocess
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd,torch
from study import load,features,STEP
from historical_targets import midpoint_target,split_masks
from baseline_extended import atomic_save
from shared_encoder_models import create,counts
from midpoint_horizons import FOLDS

def digest(paths):
 h=hashlib.sha256()
 for p in paths:
  h.update(str(p).encode())
  with p.open('rb') as f:
   for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def predict(net,windows,indices):
 vals=[];net.eval()
 with torch.no_grad():
  for chunk in np.array_split(indices,max(1,int(np.ceil(len(indices)/2048)))):vals.append(net(windows[chunk-31]).reshape(-1).numpy())
 return np.concatenate(vals)
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',default='runs/shared_encoder');p.add_argument('--resume',action='store_true');p.add_argument('--inventory-only',action='store_true');p.add_argument('--epochs',type=int,default=20);p.add_argument('--patience',type=int,default=4);p.add_argument('--folds',default='');p.add_argument('--seeds',default='11,23,37');p.add_argument('--models',default='single_head,two_heads');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True);torch.set_num_threads(1);print('phase=data_validation counts='+json.dumps(counts()),flush=True)
 d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));flowfiles=[Path('runs/trade_direction')/p[0].name for p in paths];flow=pd.concat([pd.read_parquet(p) for p in flowfiles],ignore_index=True);d=d.merge(flow,on='t',how='left',validate='one_to_one');t=d.t.to_numpy('int64');x,v=features(d,336);gd=d.gate_direction.to_numpy('float32');od=d.okx_direction.to_numpy('float32');z=np.column_stack([x[:,:8],gd,x[:,8:],od]);anomaly=(t>=pd.Timestamp('2025-06-05T02:00:00Z').value//1000)&(t<pd.Timestamp('2025-06-05T03:00:00Z').value//1000);row=v&np.isfinite(z).all(1)&~anomaly;breaks=np.r_[True,(np.diff(t)!=STEP)|~row[1:]|~row[:-1]];seg=np.cumsum(breaks);seq=pd.Series(row.astype('int64')).groupby(seg).rolling(32,min_periods=32).sum().reset_index(level=0,drop=True).fillna(0).to_numpy()==32;actual,ok=midpoint_target(t,d.mid.to_numpy(float),d.gvalid.fillna(False),2);y=(actual-d.mid.to_numpy(float)).astype('float32');anomaly=(t>=pd.Timestamp('2025-06-05T02:00:00Z').value//1000)&(t<pd.Timestamp('2025-06-05T03:00:00Z').value//1000);eligible=seq&ok&~anomaly;rows=[];splits={};ref=json.loads(Path('runs/midpoint_horizons/coverage.json').read_text())['supported']
 for start,stop in FOLDS:
  inner=(pd.Timestamp(start,tz='UTC')-pd.Timedelta(days=30)).strftime('%Y-%m-%d');tr,va,ev=split_masks(t,t+2*STEP,eligible,inner,start,stop);ii=np.flatnonzero(tr);vv=np.flatnonzero(va);ee=np.flatnonzero(ev);orig=next(q for q in ref if q['horizon_seconds']==60 and q['fold']==start);item={'fold':start,'train':len(ii),'validation':len(vv),'evaluation':len(ee),'reference_train':orig['train'],'reference_validation':orig['validation'],'reference_evaluation':orig['evaluation'],'reuse_original_exact':len(ii)==orig['train'] and len(vv)==orig['validation'] and len(ee)==orig['evaluation']};rows.append(item);splits[start]=(ii,vv,ee);print('phase=coverage',json.dumps(item),flush=True)
 (out/'coverage.json').write_text(json.dumps({'sequence_rows':32,'folds':rows,'parameters':counts()},indent=2)+'\n')
 if a.inventory_only:return
 manifest=digest(flowfiles+[p[3] for p in paths]);commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();yt=torch.tensor(y)
 for start,stop in FOLDS:
  if a.folds and start not in a.folds.split(','):continue
  ii,vv,ee=splits[start];assert min(len(ii),len(vv),len(ee))>0;mean=z[ii].mean(0);std=z[ii].std(0);std[std<1e-6]=1;xt=torch.tensor(np.nan_to_num(np.clip((z-mean)/std,-20,20)));windows=xt.unfold(0,32,1).permute(0,2,1)
  for seed in map(int,a.seeds.split(',')):
   torch.manual_seed(seed);initial_a=create('single_head');torch.manual_seed(seed);initial_b=create('two_heads');assert all(torch.equal(a,b) for a,b in zip(initial_a.encoder.parameters(),initial_b.encoder.parameters()));initial_hash=hashlib.sha256(b''.join(p.detach().numpy().tobytes() for p in initial_a.encoder.parameters())).hexdigest();del initial_a,initial_b;print(json.dumps({'phase':'initial_encoder_verified','fold':start,'seed':seed,'sha256':initial_hash}),flush=True)
   for name in a.models.split(','):
    prefix=f'{start}_{seed}_{name}';sel=out/(prefix+'_selection.json');forecast=out/(prefix+'_forecasts.parquet')
    if a.resume and sel.exists() and forecast.exists():assert json.loads(sel.read_text())['manifest']==manifest;print('reuse',prefix,flush=True);continue
    for lr in (.001,.005):
     tag=f'{prefix}_{lr}';latest=out/(tag+'_latest.pt');bestfile=out/(tag+'_best.pt');random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);net=create(name);opt=torch.optim.Adam(net.parameters(),lr=lr);begin=0;best=float('inf');best_epoch=0;stale=0;curve=[]
     if a.resume and latest.exists():
      c=torch.load(latest,map_location='cpu',weights_only=False);assert c['manifest']==manifest and c['epochs_limit']==a.epochs and c['patience']==a.patience;net.load_state_dict(c['model']);opt.load_state_dict(c['optimizer']);begin=c['epoch'];best=c['best'];best_epoch=c['best_epoch'];stale=c['stale'];curve=c['curve'];np.random.set_state(c['numpy_rng']);random.setstate(c['python_rng']);torch.set_rng_state(c['torch_rng'])
     for epoch in range(begin+1,a.epochs+1):
      if stale>=a.patience:break
      net.train();order=np.random.permutation(ii)
      for batch in np.array_split(order,max(1,int(np.ceil(len(order)/8192)))):
       opt.zero_grad();loss=(net(windows[batch-31]).reshape(-1)-yt[batch]).abs().mean();loss.backward();opt.step()
      score=float(np.mean(np.abs(predict(net,windows,vv)-y[vv])));improved=score<best-1e-6
      if improved:best=score;best_epoch=epoch;stale=0
      else:stale+=1
      curve.append({'epoch':epoch,'validation_mae':score});ck={'model':net.state_dict(),'optimizer':opt.state_dict(),'scheduler':None,'epoch':epoch,'best':best,'best_epoch':best_epoch,'stale':stale,'curve':curve,'mean':mean,'std':std,'fold':start,'seed':seed,'name':name,'lr':lr,'numpy_rng':np.random.get_state(),'python_rng':random.getstate(),'torch_rng':torch.get_rng_state(),'manifest':manifest,'epochs_limit':a.epochs,'patience':a.patience,'git_commit':commit,'initial_encoder_sha256':initial_hash};atomic_save(ck,latest)
      if improved:atomic_save(ck,bestfile)
      print(json.dumps({'phase':'train','fold':start,'seed':seed,'model':name,'lr':lr,'epoch':epoch,'validation_mae':score}),flush=True)
    opts=[torch.load(out/f'{prefix}_{lr}_best.pt',map_location='cpu',weights_only=False) for lr in (.001,.005)];c=min(opts,key=lambda c:c['best']);net=create(name);net.load_state_dict(c['model']);pred=predict(net,windows,ee);benchmark=pd.read_parquet(f'runs/temporal_moe/{start}_{seed}_single_temporal_forecasts.parquet');assert np.array_equal(t[ee],benchmark.t.to_numpy()) and np.array_equal(y[ee],benchmark.actual_change.to_numpy());result={'t':t[ee],'actual_change':y[ee],'prediction_change':pred,'benchmark_prediction':benchmark.prediction_change.to_numpy()};
    if name=='two_heads':
     hs=[];ws=[];net.eval()
     with torch.no_grad():
      for batch in np.array_split(ee,max(1,int(np.ceil(len(ee)/2048)))):
       h,w=net.components(windows[batch-31]);hs.append(h.numpy());ws.append(w.numpy())
     hs=np.concatenate(hs);ws=np.concatenate(ws);assert np.allclose((hs*ws).sum(1),pred,rtol=0,atol=2e-6);result.update({'head0':hs[:,0],'head1':hs[:,1],'weight0':ws[:,0],'weight1':ws[:,1]})
    pd.DataFrame(result).to_parquet(forecast,index=False);sel.write_text(json.dumps({'fold':start,'seed':seed,'model':name,'lr':c['lr'],'selected_epoch':c['best_epoch'],'validation_mae':c['best'],'n':len(ee),'manifest':manifest,'initial_encoder_sha256':initial_hash},indent=2));print('completed',prefix,flush=True)
 print('phase=training_complete',flush=True)
if __name__=='__main__':main()
