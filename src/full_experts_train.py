"""Frozen generalist, trainable specialist/router, and capacity-matched single."""
import argparse,hashlib,json,random,subprocess
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd,torch
from scipy.optimize import minimize_scalar
from study import load,features,STEP
from historical_targets import midpoint_target,split_masks
from temporal_moe_models import create
from temporal_moe_train import predict,digest
from midpoint_horizons import FOLDS
from baseline_extended import atomic_save
from full_experts_models import FullExperts,create_big,counts
from full_experts_verify import sha
from device_runtime import configure_device
ROOT=Path('runs/full_experts');SRC=Path('runs/temporal_moe')
def predict_device(net,win,inds,device):
 vals=[];net.eval()
 with torch.no_grad():
  for b in np.array_split(inds,max(1,int(np.ceil(len(inds)/2048)))):vals.append(net(win[b-31].to(device)).reshape(-1).cpu().numpy())
 return np.concatenate(vals)
def eval_moe(net,win,inds,g,device):
 p=[];s=[];w=[];net.eval()
 with torch.no_grad():
  for b in np.array_split(inds,max(1,int(np.ceil(len(inds)/2048)))):
   x=win[b-31].to(device);ss=net.specialist(x).reshape(-1);ww=net.router(x[:,-1,:]).softmax(1);pred=ww[:,0]*g[b].to(device)+ww[:,1]*ss;p.append(pred.cpu().numpy());s.append(ss.cpu().numpy());w.append(ww[:,1].cpu().numpy())
 return np.concatenate(p),np.concatenate(s),np.concatenate(w)
def main():
 p=argparse.ArgumentParser();p.add_argument('--resume',action='store_true');p.add_argument('--device',choices=('auto','cpu','cuda'),default='auto');p.add_argument('--epochs',type=int,default=20);p.add_argument('--patience',type=int,default=4);p.add_argument('--folds',default='');p.add_argument('--seeds',default='11,23,37');a=p.parse_args();ROOT.mkdir(parents=True,exist_ok=True);device=configure_device(a.device);print('phase=data_validation counts='+json.dumps(counts()),flush=True);verification=list(ROOT.glob('*_generalist_verified.json'));assert len(verification)==12,'all 12 generalists must be verified before fitting';d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));flowfiles=[Path('runs/trade_direction')/p[0].name for p in paths];input_manifest=digest(flowfiles+[p[3] for p in paths]);flow=pd.concat([pd.read_parquet(p) for p in flowfiles],ignore_index=True);d=d.merge(flow,on='t',how='left',validate='one_to_one');t=d.t.to_numpy('int64');x,v=features(d,336);z=np.column_stack([x[:,:8],d.gate_direction.to_numpy('float32'),x[:,8:],d.okx_direction.to_numpy('float32')]);anomaly=(t>=pd.Timestamp('2025-06-05T02:00:00Z').value//1000)&(t<pd.Timestamp('2025-06-05T03:00:00Z').value//1000);valid=v&np.isfinite(z).all(1)&~anomaly;breaks=np.r_[True,(np.diff(t)!=STEP)|~valid[1:]|~valid[:-1]];seg=np.cumsum(breaks);seq=pd.Series(valid.astype('int64')).groupby(seg).rolling(32,min_periods=32).sum().reset_index(level=0,drop=True).fillna(0).to_numpy()==32;actual,ok=midpoint_target(t,d.mid.to_numpy(float),d.gvalid.fillna(False),2);y=(actual-d.mid.to_numpy(float)).astype('float32');eligible=seq&ok&~anomaly;yt=torch.tensor(y);commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
 for fold,stop in FOLDS:
  if a.folds and fold not in a.folds.split(','):continue
  inner=(pd.Timestamp(fold,tz='UTC')-pd.Timedelta(days=30)).strftime('%Y-%m-%d');tr,va,ev=split_masks(t,t+2*STEP,eligible,inner,fold,stop);ii=np.flatnonzero(tr);vv=np.flatnonzero(va);ee=np.flatnonzero(ev);indices=np.concatenate((ii,vv,ee));print(json.dumps({'phase':'fold_coverage','fold':fold,'train':len(ii),'validation':len(vv),'evaluation':len(ee)}),flush=True)
  for seed in map(int,a.seeds.split(',')):
   meta=json.loads((ROOT/f'{fold}_{seed}_generalist_verified.json').read_text());source=Path(meta['checkpoint']);assert sha(source)==meta['checkpoint_sha256'];c=torch.load(source,map_location='cpu',weights_only=False);assert c['manifest']==input_manifest,'input data manifest differs from frozen generalist';generalist=create('single_temporal');generalist.load_state_dict(c['model']);generalist.to(device);generalist.eval();original=pd.read_parquet(SRC/f'{fold}_{seed}_single_temporal_forecasts.parquet');assert np.array_equal(t[ee],original.t.to_numpy()) and np.array_equal(y[ee],original.actual_change.to_numpy());mean=c['mean'];std=c['std'];xt=torch.tensor(np.nan_to_num(np.clip((z-mean)/std,-20,20)));win=xt.unfold(0,32,1).permute(0,2,1);gpred=np.zeros(len(t),dtype='float32');gpred[indices]=predict_device(generalist,win,indices,device);assert np.max(np.abs(gpred[ee]-original.prediction_change.to_numpy()))<=5e-5;gt=torch.tensor(gpred)
   for name in ('moe','large_single'):
    prefix=f'{fold}_{seed}_{name}';sel=ROOT/(prefix+'_selection.json');fp=ROOT/(prefix+'_forecasts.parquet')
    if a.resume and sel.exists() and fp.exists():assert json.loads(sel.read_text())['generalist_sha256']==meta['checkpoint_sha256'];print('reuse',prefix,flush=True);continue
    for lr in (.001,.005):
     tag=f'{prefix}_{lr}';latest=ROOT/(tag+'_latest.pt');bestfile=ROOT/(tag+'_best.pt');random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);net=(FullExperts(generalist,seed) if name=='moe' else create_big(seed)).to(device);opt=torch.optim.Adam([p for p in net.parameters() if p.requires_grad],lr=lr);begin=0;best=float('inf');best_epoch=0;stale=0;curve=[]
     if a.resume and latest.exists():
      cp=torch.load(latest,map_location='cpu',weights_only=False);assert cp['generalist_sha256']==meta['checkpoint_sha256'] and cp['epochs_limit']==a.epochs and cp['patience']==a.patience;net.load_state_dict(cp['model']);opt.load_state_dict(cp['optimizer']);begin=cp['epoch'];best=cp['best'];best_epoch=cp['best_epoch'];stale=cp['stale'];curve=cp['curve'];np.random.set_state(cp['numpy_rng']);random.setstate(cp['python_rng']);torch.set_rng_state(cp['torch_rng']);
      if device.type=='cuda' and cp.get('cuda_rng') is not None:torch.cuda.set_rng_state_all(cp['cuda_rng'])
     for epoch in range(begin+1,a.epochs+1):
      if stale>=a.patience:break
      net.train();order=np.random.permutation(ii)
      for batch in np.array_split(order,max(1,int(np.ceil(len(order)/8192)))):
       w=win[batch-31].to(device);opt.zero_grad()
       if name=='moe':
        sp=net.specialist(w).reshape(-1);weights=net.router(w[:,-1,:]).softmax(1);pred=weights[:,0]*gt[batch].to(device)+weights[:,1]*sp
       else:pred=net(w).reshape(-1)
       loss=(pred-yt[batch].to(device)).abs().mean();loss.backward();opt.step()
      val=eval_moe(net,win,vv,gt,device)[0] if name=='moe' else predict_device(net,win,vv,device);score=float(np.mean(np.abs(val-y[vv])));improved=score<best-1e-6
      if improved:best=score;best_epoch=epoch;stale=0
      else:stale+=1
      curve.append({'epoch':epoch,'validation_mae':score});cp={'model':net.state_dict(),'optimizer':opt.state_dict(),'scheduler':None,'epoch':epoch,'best':best,'best_epoch':best_epoch,'stale':stale,'curve':curve,'mean':mean,'std':std,'fold':fold,'seed':seed,'name':name,'lr':lr,'numpy_rng':np.random.get_state(),'python_rng':random.getstate(),'torch_rng':torch.get_rng_state(),'cuda_rng':torch.cuda.get_rng_state_all() if device.type=='cuda' else None,'generalist_sha256':meta['checkpoint_sha256'],'input_manifest':c['manifest'],'epochs_limit':a.epochs,'patience':a.patience,'git_commit':commit,'training_device':str(device)};atomic_save(cp,latest)
      if improved:atomic_save(cp,bestfile)
      print(json.dumps({'phase':'train','fold':fold,'seed':seed,'model':name,'lr':lr,'epoch':epoch,'validation_mae':score}),flush=True)
    opts=[torch.load(ROOT/f'{prefix}_{lr}_best.pt',map_location='cpu',weights_only=False) for lr in (.001,.005)];chosen=min(opts,key=lambda x:x['best']);net=(FullExperts(generalist,seed) if name=='moe' else create_big(seed)).to(device);net.load_state_dict(chosen['model']);out={'t':t[ee],'actual_change':y[ee],'generalist_prediction':original.prediction_change.to_numpy()}
    if name=='moe':
     pred,sp,w=eval_moe(net,win,ee,gt,device);_,trainsp,_=eval_moe(net,win,ii,gt,device);delta=trainsp-gpred[ii];target=y[ii]-gpred[ii];fn=lambda alpha:float(np.mean(np.abs(target-alpha*delta)));res=minimize_scalar(fn,bounds=(0,1),method='bounded',options={'xatol':1e-7});assert res.success;alpha=min((0.,float(res.x),1.),key=fn);out.update({'prediction_change':pred,'specialist_prediction':sp,'specialist_weight':w,'constant_prediction':gpred[ee]+alpha*(sp-gpred[ee])})
    else:pred=predict_device(net,win,ee,device);alpha=None;out['prediction_change']=pred
    pd.DataFrame(out).to_parquet(fp,index=False);sel.write_text(json.dumps({'fold':fold,'seed':seed,'model':name,'lr':chosen['lr'],'selected_epoch':chosen['best_epoch'],'validation_mae':chosen['best'],'n':len(ee),'generalist_sha256':meta['checkpoint_sha256'],'constant_specialist_weight_training_only':alpha},indent=2));print('completed',prefix,flush=True)
 print('phase=training_complete',flush=True)
if __name__=='__main__':main()
