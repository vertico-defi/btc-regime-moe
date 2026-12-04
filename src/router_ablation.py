"""Compare saved fold experts with dynamic and training-fitted constant weights."""
import json, os
from argparse import Namespace
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from scipy.optimize import minimize
from study import load,features,MoE,STEP
from midpoint_analysis import fold_mask
os.environ.setdefault('MPLCONFIGDIR','/tmp/btc-regime-moe-mpl')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def main():
 torch.set_num_threads(2);torch.manual_seed(2026);rng=np.random.default_rng(2026);out=Path('runs/router');out.mkdir(parents=True,exist_ok=True)
 d,_=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-08'),Path('runs/study'));t=d.t.to_numpy('int64');x,valid=features(d,336);mask,actual=fold_mask(d,x,valid);y=(actual-d.mid.to_numpy(float)).astype('float32');prev=json.load(open('runs/round2/results.json'));daily_all=[];summaries=[];points=[]
 for old in prev['folds']:
  start=old['validation_start'];stop=old['validation_end_exclusive'];lo=pd.Timestamp(start,tz='UTC').value//1000;hi=pd.Timestamp(stop,tz='UTC').value//1000;train=mask&(t<lo)&(t+2*STEP<lo);val=mask&(t>=lo)&(t<hi)&(t+2*STEP<hi);ii=np.flatnonzero(train);vv=np.flatnonzero(val);assert len(vv)==old['n'] and len(ii)==old['train_n']
  ck=torch.load(f'runs/round2/fold_{start}.pt',map_location='cpu',weights_only=False);model=MoE(16,8,True);model.load_state_dict(ck['model']);model.eval();z=np.clip((x-ck['mean'])/ck['std'],-20,20);xt=torch.tensor(z);yt=torch.tensor(y)
  with torch.no_grad():
   def expert(indices):
    zz=xt[indices];return np.column_stack([np.zeros(len(indices)),model.g(zz[:,:8]).numpy().ravel(),model.x(zz).numpy().ravel()])
   e_train=expert(ii);e=expert(vv);w=model.router(xt[vv]).softmax(1).numpy();dynamic=(e*w).sum(1)
  assert abs(float(np.mean(abs(y[vv]-dynamic)))-old['moe_mae'])<1e-4
  # Two free simplex coordinates; minimize training MAE for frozen experts.
  def fun(a):return float(np.mean(np.abs(y[ii]-e_train[:,1]*a[0]-e_train[:,2]*a[1])))
  def jac(a):
   sign=np.sign(e_train[:,1]*a[0]+e_train[:,2]*a[1]-y[ii]);return np.array([np.mean(sign*e_train[:,1]),np.mean(sign*e_train[:,2])])
  fit=minimize(fun,[1/3,1/3],jac=jac,method='SLSQP',bounds=[(0,1),(0,1)],constraints=[{'type':'ineq','fun':lambda a:1-a.sum(),'jac':lambda a:-np.ones(2)}],options={'ftol':1e-10,'maxiter':300});
  if not fit.success:raise RuntimeError('constant mixture failed: '+fit.message)
  weights=np.array([1-fit.x.sum(),*fit.x]);constant=e@weights
  # Linear MAE approximation: Adam L1, all training observations, report convergence.
  linear=torch.nn.Linear(16,1);optimizer=torch.optim.Adam(linear.parameters(),lr=.005);history=[]
  for epoch in range(25):
   for batch in np.array_split(rng.permutation(ii),max(1,int(np.ceil(len(ii)/8192)))):
    optimizer.zero_grad();loss=(linear(xt[batch]).squeeze(1)-yt[batch]).abs().mean();loss.backward();optimizer.step()
   with torch.no_grad():history.append(float((linear(xt[ii]).squeeze(1)-yt[ii]).abs().mean()))
  with torch.no_grad():lin=linear(xt[vv]).squeeze(1).numpy()
  diff=old['difference_intercept']+old['difference_coefficient']*x[vv,8];truth=y[vv];pred={'persistence':np.zeros(len(vv)),'difference_only':diff,'linear_all':lin,'constant_mix':constant,'dynamic_moe':dynamic};losses={k:abs(truth-v) for k,v in pred.items()}
  frame=pd.DataFrame({'date':pd.to_datetime(t[vv],unit='us',utc=True).strftime('%Y-%m-%d'),**losses});byday=frame.groupby('date').mean();byday['n']=frame.groupby('date').size();byday['fold']=start
  for n in ('persistence','difference_only','linear_all','constant_mix'):byday['dynamic_minus_'+n]=byday.dynamic_moe-byday[n]
  daily_all.append(byday.reset_index());means={k:float(v.mean()) for k,v in losses.items()};row={'fold':start,'end':stop,'n':len(vv),'train_n':len(ii),'mae':means,'dynamic_minus_constant':means['dynamic_moe']-means['constant_mix'],'constant_weights':weights.tolist(),'constant_training_mae':float(fit.fun),'linear_training_mae_by_epoch':history};summaries.append(row);torch.save({'model':linear.state_dict(),'mean':ck['mean'],'std':ck['std'],'constant_weights':weights,'fold':row},out/(start+'_ablation.pt'))
  for col,label in [(0,'Gate spread'),(7,'Gate volatility'),(8,'OKX minus Gate midpoint')]:
   vals=x[vv,col];edges=np.unique(np.quantile(vals,np.linspace(0,1,11)));bins=np.clip(np.searchsorted(edges[1:-1],vals,side='right'),0,max(0,len(edges)-2))
   for b in np.unique(bins):
    m=bins==b;points.append({'fold':start,'feature':label,'bin':int(b),'feature_mean':float(vals[m].mean()),'n':int(m.sum()),'persistence_weight':float(w[m,0].mean()),'gate_weight':float(w[m,1].mean()),'cross_weight':float(w[m,2].mean())})
  print(json.dumps(row),flush=True)
 daily=pd.concat(daily_all);daily.to_csv(out/'daily_differences.csv',index=False);wp=pd.DataFrame(points);wp.to_csv(out/'router_weight_bins.csv',index=False);(out/'results.json').write_text(json.dumps(summaries,indent=2))
 fig,axs=plt.subplots(1,3,figsize=(15,4))
 for ax,label in zip(axs,['Gate spread','Gate volatility','OKX minus Gate midpoint']):
  a=wp[wp.feature==label]
  for f,g in a.groupby('fold'):
   for col,color in [('persistence_weight','gray'),('gate_weight','blue'),('cross_weight','orange')]:ax.plot(g.feature_mean,g[col],color=color,alpha=.5,marker='.',lw=1)
  ax.set_title(label);ax.set_xlabel('Feature value');ax.set_ylabel('Mean expert weight')
 for label,color in [('Persistence','gray'),('Gate','blue'),('Gate+OKX','orange')]:axs[-1].plot([],[],color=color,label=label)
 axs[-1].legend(fontsize=7);fig.tight_layout();fig.savefig(out/'router_weights.png',dpi=150);plt.close(fig)
 fig,ax=plt.subplots(figsize=(13,4));ax.plot(pd.to_datetime(daily.date),daily.dynamic_minus_constant_mix,lw=.8);ax.axhline(0,color='black',lw=.8);ax.set_ylabel('Dynamic MAE − constant MAE (USDT)');ax.set_title('Paired daily effect of dynamic routing');fig.tight_layout();fig.savefig(out/'daily_routing_difference.png',dpi=150);plt.close(fig)
if __name__=='__main__':main()
