#!/usr/bin/env python3
"""Phase 1C: predeclared scalar conditional-likelihood research, CPU only."""
from pathlib import Path
import hashlib,json,os,sys,datetime as dt,platform,zipfile,math
import numpy as np,pandas as pd,scipy
from scipy.special import expit
from scipy.optimize import brentq,minimize_scalar,minimize
P=Path(__file__).resolve().parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';B=ROOT/'experiments/gate_hierarchical_moe_phase1b_20261219';OUT=P/'results';OUT.mkdir(exist_ok=True)
EPS=1e-12;PURGE=600200;BASE=1625097600000

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def ms(s):return int(pd.Timestamp(s).timestamp()*1000)
def iso(x):return pd.Timestamp(x,unit='ms',tz='UTC').isoformat()
def boundaries(a,b):
 c=a+int((b-a)*.85);w=a+int((c-a)*.8);return a,w,c,b

def gain(x,y):
 x=np.asarray(x,float);y=np.asarray(y,float)
 if len(x)==0:return {'gain':None,'derivative_zero':None,'status':'empty','loss':None}
 g0=float(np.mean((.5-y)*x))
 if not np.any(abs(x)>1e-14):return {'gain':0.,'derivative_zero':g0,'status':'flat_nonidentified','loss':float(np.log(2))}
 if g0>=0:return {'gain':0.,'derivative_zero':g0,'status':'boundary_zero','loss':float(np.log(2))}
 def grad(g):return float(np.mean((expit(g*x)-y)*x))
 hi=1.
 while grad(hi)<0 and hi<1e6:hi*=2
 if grad(hi)<0:return {'gain':None,'derivative_zero':g0,'status':'separation_or_unbracketed','loss':None}
 g=float(brentq(grad,0,hi,xtol=1e-12));return {'gain':g,'derivative_zero':g0,'status':'interior','loss':float(np.mean(np.logaddexp(0,g*x)-y*g*x)),'gradient_opt':grad(g)}
def probability_loss(p,y):
 p=np.asarray(p);y=np.asarray(y);clipped=np.clip(p,EPS,1-EPS);return float(np.mean(-y*np.log(clipped)-(1-y)*np.log1p(-clipped)))
def mixfit(p,m,y):
 p=np.asarray(p,float);m=np.asarray(m,float);y=np.asarray(y,float)
 if not len(y):return {'status':'empty','a':None,'b':None,'c':None}
 x=p-.5;z=m-.5
 def ls(a):return probability_loss(.5+a*x,y)
 s=minimize_scalar(ls,bounds=(0,1),method='bounded',options={'xatol':1e-12});a=min([0.,1.,float(s.x)],key=ls);sl=ls(a)
 if np.max(abs(z))<1e-14:return {'status':'neutral_unidentified','a':a,'b':a,'c':None,'S_W_loss':sl,'R_W_loss':sl,'rank':int(np.linalg.matrix_rank(np.column_stack((x,z))))}
 def lr(v):return probability_loss(.5+v[0]*x+v[1]*z,y)
 sol=minimize(lr,[a,0.],method='SLSQP',bounds=[(0,1),(0,1)],constraints=[{'type':'ineq','fun':lambda v:1-v[0]-v[1]}],options={'ftol':1e-12,'maxiter':500});
 def edge(fn):
  q=minimize_scalar(fn,bounds=(0,1),method='bounded',options={'xatol':1e-12});return min([0.,1.,float(q.x)],key=fn)
 e=edge(lambda v:lr([0,v]));f=edge(lambda v:lr([v,1-v]));candidates=[[a,0],[0,e],[f,1-f],[0,0],[1,0],[0,1]]
 if sol.success and np.isfinite(sol.fun) and min(sol.x)>=-1e-9 and sum(sol.x)<=1+1e-9:candidates.append(sol.x)
 best=min(candidates,key=lr);rl=lr(best)
 if rl>sl+1e-10:raise ArithmeticError('nesting failure')
 rank=int(np.linalg.matrix_rank(np.column_stack((x,z)),tol=1e-12));status='identified' if rank==2 else 'rank_deficient'
 return {'status':status,'a':a,'b':float(best[0]),'c':float(best[1]),'S_W_loss':sl,'R_W_loss':rl,'rank':rank,'solver_success':bool(sol.success),'solver_message':str(sol.message)}
def calcscore(p,y):
 if not len(y):return {'n':0,'log_loss':None,'brier':None,'accuracy':None,'ties':0,'clipped':0}
 p=np.asarray(p,float);return {'n':len(y),'log_loss':probability_loss(p,y),'brier':float(np.mean((p-y)**2)),'accuracy':float(np.mean((p>.5)==y)),'ties':int((p==.5).sum()),'clipped':int(((p<EPS)|(p>1-EPS)).sum())}
def clusters(t):
 if not len(t):return 0,0,0.
 # Observed-hit windows [t+100ms,t+600100ms]; touching windows merge.
 last=-1;counts=[];n=0
 for q in t:
  if int(q)+100>last:
   if n:counts.append(n)
   n=1;last=int(q)+600100
  else:n+=1;last=max(last,int(q)+600100)
 counts.append(n);return len(counts),max(counts),max(counts)/len(t)

def main():
 before=json.loads((B/'RUN_MANIFEST.json').read_text());paths=[A/'split_manifest.json',A/'data/phase0_corrected.csv',A/'data/features.csv'];hashes={}
 for p in paths:
  h=sha(p);expected=before['files'].get(str(p));assert h==expected,(str(p),h,expected);hashes[str(p)]=h
 upstream=json.loads((A/'RUN_MANIFEST.json').read_text());assert sha(A/'features.py')==upstream['files']['features.py'];assert sha(A/'data/midpoint_hashes.json')==upstream['files']['data/midpoint_hashes.json'];assert sha(A/'RUN_MANIFEST.json')==before['files'][str(A/'RUN_MANIFEST.json')]
 spec=json.loads(paths[0].read_text());splits=[]
 for x in spec['folds']:
  a,b=map(ms,x['A']);s,w,c,e=boundaries(a,b);splits.append({'fold':x['fold'],'A':[iso(s),iso(e)],'F':[iso(s),iso(w)],'W':[iso(w),iso(c)],'V':[iso(c),iso(e)],'milliseconds':[s,w,c,e]})
 config={'protocol_sha256':sha(P/'PROTOCOL.md'),'study_sha256':sha(P/'study.py'),'tests_sha256':sha(P/'test_study.py'),'input_hashes':hashes,'baseline_manifest_sha256':sha(A/'RUN_MANIFEST.json'),'phase1b_manifest_sha256':sha(B/'RUN_MANIFEST.json'),'feature_source_sha256':sha(A/'features.py'),'grid_manifest_sha256':sha(A/'data/midpoint_hashes.json'),'epsilon_feature':1e-8,'epsilon_log':EPS,'bootstrap_seed':20261219,'bootstrap_draws':5000,'block_days':7,'groups':['disagree','agree','all','disagree_low','disagree_high','agree_low','agree_high'],'splits':splits,'validation_only_reporting':True,'cluster_rule':'merge touching or overlapping scheduled [t+100ms,t+600100ms] windows among observed hits within each fold/block/group','python':sys.version,'platform':platform.platform(),'numpy':np.__version__,'pandas':pd.__version__,'scipy':scipy.__version__}
 (P/'CONFIG_FROZEN.json').write_text(json.dumps(config,indent=2));(P/'SPLITS.json').write_text(json.dumps(splits,indent=2));print('FROZEN',json.dumps(splits),flush=True)
 # Only read A-period rows; hashing above is identity verification, not outcome selection.
 start=ms('2022-01-01T00:00:00Z');end=ms('2024-08-01T00:00:00Z');skip=(start-BASE)//60000;n=(end-start)//60000
 kwargs={'skiprows':range(1,int(skip)+1),'nrows':int(n)};d=pd.read_csv(paths[1],**kwargs);v=pd.read_csv(paths[2],**kwargs);assert np.array_equal(d.decision_utc_ms,v.decision_utc_ms);t=d.decision_utc_ms.to_numpy('int64');assert len(t)==n and np.all(np.diff(t)==60000) and t[0]==start and t[-1]<end
 T=v.trend.to_numpy(float);Z=v.z.to_numpy(float);eligible=d.eligible_at_t.to_numpy(bool)&np.isfinite(T)&np.isfinite(Z)&np.isfinite(v.log_vol.to_numpy(float));obs=d.label_observed.to_numpy(bool);o=d.outcome.to_numpy();hits=np.isin(o,[1,2]);y=(o==1).astype(float);grid=np.memmap(ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64');vol=np.full(len(t),np.nan);sel=np.flatnonzero(eligible)
 for i in range(0,len(sel),8192):
  idx=sel[i:i+8192];slots=((t[idx]-BASE)//100)[:,None]-600*np.arange(30,-1,-1)[None,:];price=np.asarray(grid[slots]);assert np.isfinite(price).all() and (price>0).all();logs=np.log(price);rr=np.diff(logs,axis=1);vv=rr.std(axis=1,ddof=0);vol[idx]=vv
  if i==0:
   scale=np.maximum(vv,1e-8);rT=(logs[:,-1]-logs[:,-6])/(np.sqrt(5)*scale);prev=logs[:,:-1];rZ=(logs[:,-1]-prev.mean(1))/np.maximum(prev.std(1,ddof=0),1e-8);assert np.allclose(T[idx],rT,atol=1e-11,rtol=1e-11) and np.allclose(Z[idx],rZ,atol=1e-10,rtol=1e-11);assert np.allclose(v.log_vol.to_numpy()[idx],np.log(scale),atol=1e-11)
 print('FEATURES_VERIFIED',len(sel),flush=True)
 counts=[];integrity=[];coeff=[];scores=[];daily_rows=[];daily_by_fold={};frozen_group_cut={}
 for sp in splits:
  a,w,c,e=sp['milliseconds'];fm=eligible&(t>=a)&(t<w)&(t+PURGE<w);frozen_group_cut[str(sp['fold'])]=float(np.median(vol[fm]))
 (P/'GROUP_THRESHOLDS.json').write_text(json.dumps(frozen_group_cut,indent=2));print('ALL_THRESHOLDS_FROZEN',json.dumps(frozen_group_cut),flush=True)
 expected_fit=[35907,68611,83509];expected_val=[6731,3837,14312]
 for sp in splits:
  fold=sp['fold'];a,w,c,e=sp['milliseconds'];original_fit=eligible&obs&hits&(t>=a)&(t<c)&(t+PURGE<c);original_val=eligible&obs&hits&(t>=c)&(t+PURGE<e);assert int(original_fit.sum())==expected_fit[fold-1] and int(original_val.sum())==expected_val[fold-1],(fold,original_fit.sum(),original_val.sum());fm=eligible&(t>=a)&(t<w)&(t+PURGE<w);wm=eligible&(t>=w)&(t<c)&(t+PURGE<c);vm=eligible&(t>=c)&(t<e)&(t+PURGE<e);assert not (fm&wm).any() and not(wm&vm).any();med=frozen_group_cut[str(fold)]
  integrity.append({'fold':fold,'original_fit_hits':int(original_fit.sum()),'original_validation_hits':int(original_val.sum()),'F_hits':int((fm&obs&hits).sum()),'W_hits':int((wm&obs&hits).sum()),'new_boundary_hit_removals':int(original_fit.sum()-(fm&obs&hits).sum()-(wm&obs&hits).sum()),'volatility_median_F_all_eligible':med})
  product=T*Z;group={'disagree':product>0,'agree':product<0,'all':np.ones(len(t),bool),'disagree_low':(product>0)&(vol<=med),'disagree_high':(product>0)&(vol>med),'agree_low':(product<0)&(vol<=med),'agree_high':(product<0)&(vol>med)}
  for name,g in group.items():
   for block,l,r,mask in [('F',a,w,fm),('W',w,c,wm),('V',c,e,vm)]:
    z=mask&g;h=z&obs&hits;cn,largest,share=clusters(t[h]);counts.append({'fold':fold,'group':name,'block':block,'eligible':int(z.sum()),'observed_neither':int((z&obs&(o==0)).sum()),'censored':int((z&~obs).sum()),'upper':int((z&obs&(o==1)).sum()),'lower':int((z&obs&(o==2)).sum()),'zero_product':int((z&(product==0)).sum()),'boundary_purged':int((eligible&g&(t>=l)&(t<r)&(t+PURGE>=r)).sum()),'active_hit_dates':len(np.unique(t[h]//86400000)),'hit_clusters':cn,'largest_cluster_hits':largest,'largest_cluster_share':share})
   f=fm&g&obs&hits;q=wm&g&obs&hits;vsel=vm&g&obs&hits;yy=y[f];gt=gain(T[f],yy);gm=gain(-Z[f],yy)
   item={'fold':fold,'group':name,'trend_gain':gt['gain'],'trend_status':gt['status'],'trend_derivative_at_zero':gt['derivative_zero'],'reversion_gain':gm['gain'],'reversion_status':gm['status'],'reversion_derivative_at_zero':gm['derivative_zero']}
   if gt['gain'] is None or gm['gain'] is None or not q.any():item.update(status='unsupported_F_or_W');coeff.append(item);continue
   pf=expit(gt['gain']*T[q]);mf=expit(-gm['gain']*Z[q]);m=mixfit(pf,mf,y[q]);item.update(m);coeff.append(item)
   if m.get('a') is None:continue
   if not vsel.any():scores.append({'fold':fold,'group':name,'model':'all','n':0,'status':'no_validation_hits'});continue
   pp=expit(gt['gain']*T[vsel]);mm=expit(-gm['gain']*Z[vsel]);ss=.5+m['a']*(pp-.5);rr=ss if m['c'] is None else .5+m['b']*(pp-.5)+m['c']*(mm-.5);yv=y[vsel]
   for model,pr in [('neutral',np.full(len(pp),.5)),('trend',pp),('reversion',mm),('shrink',ss),('combined',rr)]:
    row={'fold':fold,'group':name,'model':model,**calcscore(pr,yv),'nonneutral_predictions':int((pr!=.5).sum())};
    if model=='trend':row['stable_logit_loss']=float(np.mean(np.logaddexp(0,gt['gain']*T[vsel])-yv*gt['gain']*T[vsel]))
    if model=='reversion':row['stable_logit_loss']=float(np.mean(np.logaddexp(0,-gm['gain']*Z[vsel])+yv*gm['gain']*Z[vsel]))
    scores.append(row)
   if name=='disagree':
    loss=lambda p:-(yv*np.log(np.clip(p,EPS,1-EPS))+(1-yv)*np.log(np.clip(1-p,EPS,1-EPS)));delta=loss(rr)-loss(ss);mdelta=loss(mm)-np.log(2);days=t[vsel]//86400000;first=c//86400000;last=(e-1)//86400000;all_days=np.arange(first,last+1);ssums=np.bincount(days-first,weights=delta,minlength=len(all_days));msums=np.bincount(days-first,weights=mdelta,minlength=len(all_days));ns=np.bincount(days-first,minlength=len(all_days));daily_by_fold[fold]=(ssums,ns)
    for i,day in enumerate(all_days):daily_rows.append({'fold':fold,'date':str(dt.date(1970,1,1)+dt.timedelta(days=int(day))),'hits':int(ns[i]),'R_minus_S_loss_sum':float(ssums[i]),'M_minus_neutral_loss_sum':float(msums[i])})
  print('FOLD_COMPLETE',fold,'original_fit_hits',int(original_fit.sum()),'validation_hits',int(original_val.sum()),'volatility_cutoff',med,flush=True)
 for name,data in [('counts.csv',counts),('split_reconciliation.csv',integrity),('coefficients.csv',coeff),('scores.csv',scores),('daily_paired.csv',daily_rows)]:pd.DataFrame(data).to_csv(OUT/name,index=False)
 (P/'GROUP_THRESHOLDS.json').write_text(json.dumps(frozen_group_cut,indent=2));
 assert len(daily_by_fold)==3,'primary unsupported fold: pooling withheld'
 date_ranges=[set(pd.to_datetime([r['date'] for r in daily_rows if r['fold']==f])) for f in (1,2,3)];assert all(date_ranges[i].isdisjoint(date_ranges[j]) for i in range(3) for j in range(i))
 point=sum(x.sum() for x,n in daily_by_fold.values())/sum(n.sum() for x,n in daily_by_fold.values());rng=np.random.default_rng(20261219);draw=[]
 for _ in range(5000):
  total=0.;n_total=0
  for x,n in daily_by_fold.values():
   L=len(x);assert L>=7;starts=rng.integers(0,L-6,size=(L+6)//7);idx=(starts[:,None]+np.arange(7)).ravel()[:L];total+=x[idx].sum();n_total+=n[idx].sum()
  draw.append(total/n_total if n_total else np.nan)
 draw=np.asarray(draw);ok=np.isfinite(draw);res={'primary':'R_minus_S_on_disagreement_validation_hits','estimate':float(point),'lower_95':float(np.quantile(draw[ok],.025)) if ok.any() else None,'upper_95':float(np.quantile(draw[ok],.975)) if ok.any() else None,'draws':5000,'valid_draws':int(ok.sum()),'undefined_draws':int((~ok).sum()),'validation_hits':int(sum(n.sum() for x,n in daily_by_fold.values())),'interpretation':'conditional on fitted parameters; folds have overlapping training histories'};(OUT/'bootstrap.json').write_text(json.dumps(res,indent=2));print('PRIMARY',json.dumps(res),flush=True)
if __name__=='__main__':main()
