"""Nested chronological tuning; evaluation quarters are never used for selection."""
import argparse,json,os,random
from pathlib import Path
from argparse import Namespace
import numpy as np,pandas as pd,torch
from study import load,features,MoE,STEP
from midpoint_analysis import fold_mask
os.environ.setdefault('MPLCONFIGDIR','/tmp/btc-regime-moe-mpl')
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',default='runs/nested');p.add_argument('--epochs',type=int,default=8);a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True);torch.set_num_threads(2)
 d,_=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));t=d.t.to_numpy('int64');x,valid=features(d,336);mask,actual=fold_mask(d,x,valid);y=(actual-d.mid.to_numpy(float)).astype('float32');folds=[('2025-07-01','2025-10-01'),('2025-10-01','2026-01-01'),('2026-01-01','2026-04-01'),('2026-04-01','2026-07-01')];allrows=[];daily=[];curves=[]
 for start,stop in folds:
  lo=pd.Timestamp(start,tz='UTC');hi=pd.Timestamp(stop,tz='UTC');inner=lo-pd.Timedelta(days=30);us=lambda x:int(x.value//1000);tr=mask&(t<us(inner))&(t+2*STEP<us(inner));val=mask&(t>=us(inner))&(t<us(lo))&(t+2*STEP<us(lo));ev=mask&(t>=us(lo))&(t<us(hi))&(t+2*STEP<us(hi));ii=np.flatnonzero(tr);vv=np.flatnonzero(val);ee=np.flatnonzero(ev);print(json.dumps({'fold':start,'train':len(ii),'inner_validation':len(vv),'evaluation':len(ee)}),flush=True)
  mean=x[ii].mean(0);std=x[ii].std(0);std[std<1e-6]=1;xt=torch.tensor(np.clip((x-mean)/std,-20,20));yt=torch.tensor(y)
  for seed in (11,23,37):
   dest=out/(start+'_'+str(seed)+'.json');predfile=out/(start+'_'+str(seed)+'.parquet')
   if dest.exists() and predfile.exists():
    row=json.loads(dest.read_text());allrows.append(row);daily.append(pd.read_parquet(predfile));curves.extend(row['curves']);print('reuse',start,seed,flush=True);continue
   chosen={};curve=[]
   for name in ('linear','moe'):
    best=float('inf');selected=None
    for lr in (.001,.005):
     random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);net=torch.nn.Linear(16,1) if name=='linear' else MoE(16,8,True);opt=torch.optim.Adam(net.parameters(),lr=lr)
     for epoch in range(1,a.epochs+1):
      net.train();order=np.random.permutation(ii)
      for batch in np.array_split(order,max(1,int(np.ceil(len(order)/8192)))):
       opt.zero_grad();loss=(net(xt[batch]).reshape(-1)-yt[batch]).abs().mean();loss.backward();opt.step()
      net.eval()
      with torch.no_grad():score=float((net(xt[vv]).reshape(-1)-yt[vv]).abs().mean())
      point={'fold':start,'seed':seed,'model':name,'lr':lr,'epoch':epoch,'validation_mae':score};curve.append(point)
      if score<best:
       best=score;selected={'model':{k:v.detach().clone() for k,v in net.state_dict().items()},'lr':lr,'epoch':epoch,'validation_mae':score,'mean':mean,'std':std,'seed':seed,'fold':start};torch.save(selected,out/f'{start}_{seed}_{name}_best.pt')
     print(json.dumps({'fold':start,'seed':seed,'model':name,'lr':lr,'last_validation':score,'best':best}),flush=True)
    net=torch.nn.Linear(16,1) if name=='linear' else MoE(16,8,True);net.load_state_dict(selected['model']);net.eval()
    with torch.no_grad():chosen[name]=net(xt[ee]).reshape(-1).numpy()
    chosen[name+'_selection']={k:selected[k] for k in ('lr','epoch','validation_mae')}
   error_linear=np.abs(y[ee]-chosen['linear']);error_moe=np.abs(y[ee]-chosen['moe']);frame=pd.DataFrame({'date':pd.to_datetime(t[ee],unit='us',utc=True).strftime('%Y-%m-%d'),'linear_loss':error_linear,'moe_loss':error_moe});by=frame.groupby('date').agg(n=('linear_loss','size'),linear_sum=('linear_loss','sum'),moe_sum=('moe_loss','sum')).reset_index();by['fold']=start;by['seed']=seed;by['moe_minus_linear']=(by.moe_sum-by.linear_sum)/by.n;by.to_parquet(predfile,index=False);daily.append(by)
   row={'fold':start,'end':stop,'seed':seed,'n':len(ee),'linear_mae':float(error_linear.mean()),'moe_mae':float(error_moe.mean()),'moe_minus_linear':float(error_moe.mean()-error_linear.mean()),'linear_selection':chosen['linear_selection'],'moe_selection':chosen['moe_selection'],'curves':curve};dest.write_text(json.dumps(row,indent=2));allrows.append(row);curves.extend(curve);print(json.dumps({k:v for k,v in row.items() if k!='curves'}),flush=True)
 pd.DataFrame(curves).to_csv(out/'learning_curves.csv',index=False);pd.concat(daily).to_csv(out/'daily_paired.csv',index=False);(out/'summary.json').write_text(json.dumps([{k:v for k,v in r.items() if k!='curves'} for r in allrows],indent=2));c=pd.DataFrame(curves);fig,axs=plt.subplots(2,2,figsize=(12,8));
 for ax,(fold,g) in zip(axs.ravel(),c.groupby('fold')):
  for (model,lr),h in g.groupby(['model','lr']):z=h.groupby('epoch').validation_mae.mean();ax.plot(z.index,z.values,label=f'{model} lr={lr}')
  ax.axvline(3,color='gray',ls='--');ax.set_title(fold);ax.set_xlabel('Epoch');ax.set_ylabel('Inner validation MAE');ax.legend(fontsize=7)
 fig.tight_layout();fig.savefig(out/'learning_curves.png',dpi=150);print('nested comparison complete',flush=True)
if __name__=='__main__':main()
