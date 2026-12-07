"""Benchmark representative full-expert checkpoint without altering study artifacts."""
import argparse,copy,json,platform,time
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd,torch
from study import load,features,STEP
from historical_targets import midpoint_target,split_masks
from temporal_moe_models import create
from temporal_moe_train import predict
from full_experts_models import FullExperts
OUT=Path('runs/device_benchmark');FOLD='2025-07-01';SEED=11

def sync(device):
 if device.type=='cuda':torch.cuda.synchronize(device)
def init(cp,device):
 gen=create('single_temporal');net=FullExperts(gen,SEED);net.load_state_dict(cp['model']);net.to(device);opt=torch.optim.Adam([p for p in net.parameters() if p.requires_grad]);opt.load_state_dict(copy.deepcopy(cp['optimizer']));return net,opt
def step(net,opt,x,y,g,device):
 x=x.to(device);y=y.to(device);g=g.to(device);opt.zero_grad();sp=net.specialist(x).reshape(-1);weights=net.router(x[:,-1,:]).softmax(1);pred=weights[:,0]*g+weights[:,1]*sp;loss=(pred-y).abs().mean();loss.backward();opt.step();return float(loss.detach())
def validation(net,x,y,g,device):
 with torch.no_grad():
  x=x.to(device);y=y.to(device);g=g.to(device);sp=net.specialist(x).reshape(-1);w=net.router(x[:,-1,:]).softmax(1);pred=w[:,0]*g+w[:,1]*sp;return pred.cpu().numpy(),float((pred-y).abs().mean().cpu())
def main():
 p=argparse.ArgumentParser();p.add_argument('--batch-size',type=int,default=4096);p.add_argument('--batches',type=int,default=3);p.add_argument('--repeats',type=int,default=3);p.add_argument('--threads',default='1,4');a=p.parse_args();OUT.mkdir(parents=True,exist_ok=True);torch.set_num_threads(1);tag=f'{FOLD}_{SEED}_moe';sel=json.loads(Path(f'runs/full_experts/{tag}_selection.json').read_text());source=Path(f"runs/full_experts/{tag}_{sel['lr']}_best.pt");cp=torch.load(source,map_location='cpu',weights_only=False);print('phase=prepare_real_batches',flush=True)
 d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));flow=pd.concat([pd.read_parquet(Path('runs/trade_direction')/p[0].name) for p in paths],ignore_index=True);d=d.merge(flow,on='t',how='left',validate='one_to_one');t=d.t.to_numpy('int64');x,v=features(d,336);z=np.column_stack([x[:,:8],d.gate_direction.to_numpy('float32'),x[:,8:],d.okx_direction.to_numpy('float32')]);anomaly=(t>=pd.Timestamp('2025-06-05T02:00:00Z').value//1000)&(t<pd.Timestamp('2025-06-05T03:00:00Z').value//1000);valid=v&np.isfinite(z).all(1)&~anomaly;breaks=np.r_[True,(np.diff(t)!=STEP)|~valid[1:]|~valid[:-1]];seg=np.cumsum(breaks);seq=pd.Series(valid.astype('int64')).groupby(seg).rolling(32,min_periods=32).sum().reset_index(level=0,drop=True).fillna(0).to_numpy()==32;actual,ok=midpoint_target(t,d.mid.to_numpy(float),d.gvalid.fillna(False),2);y=(actual-d.mid.to_numpy(float)).astype('float32');eligible=seq&ok&~anomaly;tr,va,_=split_masks(t,t+2*STEP,eligible,'2025-06-01',FOLD,'2025-10-01');rng=np.random.default_rng(20261207);train=rng.choice(np.flatnonzero(tr),a.batch_size*a.batches,replace=False);validx=rng.choice(np.flatnonzero(va),a.batch_size,replace=False);xt=torch.tensor(np.nan_to_num(np.clip((z-cp['mean'])/cp['std'],-20,20)));win=xt.unfold(0,32,1).permute(0,2,1);batchx=win[train-31].contiguous();batchy=torch.tensor(y[train]);vx=win[validx-31].contiguous();vy=torch.tensor(y[validx]);gen=create('single_temporal');prefix=f'{FOLD}_{SEED}_single_temporal';gs=json.loads(Path(f'runs/temporal_moe/{prefix}_selection.json').read_text());gc=torch.load(f"runs/temporal_moe/{prefix}_{gs['lr']}_best.pt",map_location='cpu',weights_only=False);gen.load_state_dict(gc['model']);netcheck=FullExperts(gen,SEED);netcheck.load_state_dict(cp['model']);assert all(torch.equal(value,cp['model']['generalist.'+key]) for key,value in gc['model'].items());g=torch.tensor(predict(gen,win,train));vg=torch.tensor(predict(gen,win,validx));del d,flow,xt,win,z
 configs=[('cpu',int(n)) for n in a.threads.split(',')];
 if torch.cuda.is_available():configs.append(('cuda',1))
 results=[];baseline_pred=None;baseline_loss=None;baseline_after_pred=None;baseline_step_loss=None;validity={}
 for typ,threads in configs:
  device=torch.device(typ);torch.set_num_threads(threads);print('phase=benchmark',typ,threads,flush=True)
  try:
   model,opt=init(cp,device);model.train();step(model,opt,batchx[:a.batch_size],batchy[:a.batch_size],g[:a.batch_size],device);validation(model,vx,vy,vg,device);sync(device);del model,opt
   ref,opt=init(cp,device);ref.eval();pp,ll=validation(ref,vx,vy,vg,device);sync(device)
   if baseline_pred is None:baseline_pred=pp;baseline_loss=ll
   delta=float(np.max(np.abs(pp-baseline_pred)));lossdelta=abs(ll-baseline_loss);np.testing.assert_allclose(pp,baseline_pred,rtol=1e-5,atol=5e-5);assert lossdelta<=5e-5,(typ,lossdelta);ref.train();step_loss=step(ref,opt,batchx[:a.batch_size],batchy[:a.batch_size],g[:a.batch_size],device);ref.eval();after,_=validation(ref,vx,vy,vg,device);sync(device);
   if baseline_after_pred is None:baseline_after_pred=after;baseline_step_loss=step_loss
   afterdelta=float(np.max(np.abs(after-baseline_after_pred)));steplossdelta=abs(step_loss-baseline_step_loss);np.testing.assert_allclose(after,baseline_after_pred,rtol=1e-5,atol=5e-5);assert steplossdelta<=5e-5,(typ,steplossdelta)
   durations=[];vals=[]
   for _ in range(a.repeats):
    model,opt=init(cp,device);model.train();sync(device);start=time.perf_counter()
    for i in range(a.batches):
     q=slice(i*a.batch_size,(i+1)*a.batch_size);step(model,opt,batchx[q],batchy[q],g[q],device)
    sync(device);durations.append(time.perf_counter()-start);model.eval();sync(device);start=time.perf_counter();validation(model,vx,vy,vg,device);sync(device);vals.append(time.perf_counter()-start)
   path=OUT/f'checkpoint_{typ}_{threads}.pt';torch.save({'model':model.state_dict(),'optimizer':opt.state_dict(),'device_test':typ},path);saved=torch.load(path,map_location='cpu',weights_only=False);restored,opt2=init(cp,device);restored.load_state_dict(saved['model']);opt2.load_state_dict(saved['optimizer']);restored.eval();p1,_=validation(model,vx,vy,vg,device);p2,_=validation(restored,vx,vy,vg,device);np.testing.assert_allclose(p1,p2,rtol=0,atol=1e-6);model.train();restored.train();step(model,opt,batchx[:a.batch_size],batchy[:a.batch_size],g[:a.batch_size],device);step(restored,opt2,batchx[:a.batch_size],batchy[:a.batch_size],g[:a.batch_size],device);model.eval();restored.eval();resume1,_=validation(model,vx,vy,vg,device);resume2,_=validation(restored,vx,vy,vg,device);np.testing.assert_allclose(resume1,resume2,rtol=0,atol=1e-6)
   item={'device':typ,'threads':threads,'training_seconds_median':float(np.median(durations)),'validation_seconds_median':float(np.median(vals)),'training_seconds':durations,'validation_seconds':vals,'max_prediction_difference_vs_cpu':delta,'loss_difference_vs_cpu':lossdelta,'post_update_prediction_max_difference':afterdelta,'training_loss_difference_vs_cpu':steplossdelta,'reload_max_difference':float(np.max(np.abs(p1-p2))),'resumed_adam_prediction_max_difference':float(np.max(np.abs(resume1-resume2))),'cuda_peak_memory_bytes':int(torch.cuda.max_memory_allocated()) if typ=='cuda' else None,'verified':True};results.append(item);print(json.dumps(item),flush=True)
  except Exception as e:
   item={'device':typ,'threads':threads,'verified':False,'error':f'{type(e).__name__}: {e}'};results.append(item);print(json.dumps(item),flush=True)
  finally:
   if typ=='cuda':torch.cuda.empty_cache()
 good=[x for x in results if x['verified']];assert good;fast=min(good,key=lambda x:x['training_seconds_median']+x['validation_seconds_median']);info={'source_checkpoint':str(source),'batch_size':a.batch_size,'batches_per_repeat':a.batches,'validation_examples':len(vy),'repeats':a.repeats,'transfer_included':True,'prediction_tolerance':'rtol=1e-5 atol=5e-5; loss absolute <=5e-5','torch_version':torch.__version__,'cuda_runtime':torch.version.cuda,'gpu_name':torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,'host':platform.node(),'results':results,'fastest_verified':fast};(OUT/'benchmark.json').write_text(json.dumps(info,indent=2)+'\n');(OUT/'recommendation.json').write_text(json.dumps({'device':fast['device'],'threads':fast['threads'],'torch_version':torch.__version__,'gpu_name':info['gpu_name'],'host':info['host'],'source':'representative full-expert training and validation with transfers','verified':True,'cpu_threads':min((x for x in good if x['device']=='cpu'),key=lambda x:x['training_seconds_median']+x['validation_seconds_median'])['threads']},indent=2)+'\n');print('phase=benchmark_complete',json.dumps(info),flush=True)
if __name__=='__main__':main()
