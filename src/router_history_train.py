"""Train matched routers against cached forecasts from frozen real-history experts."""
import argparse,json,random,subprocess
from pathlib import Path
import numpy as np,pandas as pd,torch
from torch import nn
from baseline_extended import atomic_save
from midpoint_horizons import FOLDS
ROOT=Path('runs/router_history')
class Router(nn.Module):
 def __init__(self):super().__init__();self.net=nn.Sequential(nn.Linear(25,12),nn.Tanh(),nn.Linear(12,3))
 def forward(self,x,e):return (self.net(x).softmax(1)*e).sum(1)
def main():
 p=argparse.ArgumentParser();p.add_argument('--resume',action='store_true');p.add_argument('--epochs',type=int,default=20);p.add_argument('--patience',type=int,default=4);p.add_argument('--folds',default='');p.add_argument('--seeds',default='11,23,37');a=p.parse_args();torch.set_num_threads(1);assert sum(q.numel() for q in Router().parameters())==351;commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
 for fold,_ in FOLDS:
  if a.folds and fold not in a.folds.split(','):continue
  for seed in map(int,a.seeds.split(',')):
   cache=ROOT/f'{fold}_{seed}_cache.npz';meta=json.loads((ROOT/f'{fold}_{seed}_cache.json').read_text());data=np.load(cache);split=data['split'];ii=np.flatnonzero(split==0);vv=np.flatnonzero(split==1);ee=np.flatnonzero(split==2);assert (len(ii),len(vv),len(ee))==(meta['train'],meta['validation'],meta['evaluation']);actual=data['y'];experts=torch.tensor(data['experts']);yt=torch.tensor(actual);current=data['current'];history=data['history'];control=data['control'];hmean=(history[ii].astype('float64').sum(0)+control[ii].astype('float64').sum(0))/(2*len(ii));hvar=(((history[ii]-hmean)**2).sum(0)+((control[ii]-hmean)**2).sum(0))/(2*len(ii));hstd=np.sqrt(hvar);hstd[hstd<1e-6]=1;hmean=hmean.astype('float32');hstd=hstd.astype('float32');print(json.dumps({'phase':'router_fold','fold':fold,'seed':seed,'train':len(ii),'validation':len(vv),'evaluation':len(ee),'cache_sha256':meta['cache_sha256']}),flush=True)
   for name,h in [('history',history),('control',control)]:
    prefix=f'{fold}_{seed}_{name}';sel=ROOT/(prefix+'_selection.json');fp=ROOT/(prefix+'_forecasts.parquet')
    if a.resume and sel.exists() and fp.exists():assert json.loads(sel.read_text())['cache_sha256']==meta['cache_sha256'];print('reuse',prefix,flush=True);continue
    xx=torch.tensor(np.column_stack([current,np.clip((h-hmean)/hstd,-20,20)]),dtype=torch.float32)
    for lr in (.001,.005):
     tag=f'{prefix}_{lr}';latest=ROOT/(tag+'_latest.pt');bestfile=ROOT/(tag+'_best.pt');random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);net=Router();opt=torch.optim.Adam(net.parameters(),lr=lr);begin=0;best=float('inf');best_epoch=0;stale=0;curve=[]
     if a.resume and latest.exists():
      c=torch.load(latest,map_location='cpu',weights_only=False);assert c['cache_sha256']==meta['cache_sha256'] and c['epochs_limit']==a.epochs and c['patience']==a.patience;net.load_state_dict(c['model']);opt.load_state_dict(c['optimizer']);begin=c['epoch'];best=c['best'];best_epoch=c['best_epoch'];stale=c['stale'];curve=c['curve'];np.random.set_state(c['numpy_rng']);random.setstate(c['python_rng']);torch.set_rng_state(c['torch_rng'])
     for epoch in range(begin+1,a.epochs+1):
      if stale>=a.patience:break
      net.train();order=np.random.permutation(ii)
      for batch in np.array_split(order,max(1,int(np.ceil(len(order)/8192)))):
       opt.zero_grad();loss=(net(xx[batch],experts[batch])-yt[batch]).abs().mean();loss.backward();opt.step()
      net.eval()
      with torch.no_grad():score=float((net(xx[vv],experts[vv])-yt[vv]).abs().mean())
      improved=score<best-1e-6
      if improved:best=score;best_epoch=epoch;stale=0
      else:stale+=1
      curve.append({'epoch':epoch,'validation_mae':score});ck={'model':net.state_dict(),'optimizer':opt.state_dict(),'scheduler':None,'epoch':epoch,'best':best,'best_epoch':best_epoch,'stale':stale,'curve':curve,'hidden_mean':hmean,'hidden_std':hstd,'fold':fold,'seed':seed,'condition':name,'lr':lr,'numpy_rng':np.random.get_state(),'python_rng':random.getstate(),'torch_rng':torch.get_rng_state(),'cache_sha256':meta['cache_sha256'],'source_checkpoint_sha256':meta['source_checkpoint_sha256'],'epochs_limit':a.epochs,'patience':a.patience,'git_commit':commit};atomic_save(ck,latest)
      if improved:atomic_save(ck,bestfile)
      print(json.dumps({'phase':'router_train','fold':fold,'seed':seed,'condition':name,'lr':lr,'epoch':epoch,'validation_mae':score}),flush=True)
    opts=[torch.load(ROOT/f'{prefix}_{lr}_best.pt',map_location='cpu',weights_only=False) for lr in (.001,.005)];c=min(opts,key=lambda x:x['best']);net=Router();net.load_state_dict(c['model']);net.eval()
    with torch.no_grad():pred=net(xx[ee],experts[ee]).numpy()
    single=pd.read_parquet(f'runs/temporal_moe/{fold}_{seed}_single_temporal_forecasts.parquet');assert np.array_equal(data['t'][ee],single.t.to_numpy()) and np.array_equal(actual[ee],single.actual_change.to_numpy());pd.DataFrame({'t':data['t'][ee],'actual_change':actual[ee],'prediction_change':pred,'original_prediction':data['original'][ee],'single_prediction':single.prediction_change.to_numpy()}).to_parquet(fp,index=False);sel.write_text(json.dumps({'fold':fold,'seed':seed,'condition':name,'lr':c['lr'],'selected_epoch':c['best_epoch'],'validation_mae':c['best'],'n':len(ee),'cache_sha256':meta['cache_sha256'],'source_checkpoint_sha256':meta['source_checkpoint_sha256']},indent=2));print('completed',prefix,flush=True)
   data.close()
 print('phase=router_training_complete',flush=True)
if __name__=='__main__':main()
