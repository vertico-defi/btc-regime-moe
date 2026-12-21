#!/usr/bin/env python3
"""Read-only Phase 1B diagnostics; no training or calibration fitting."""
from pathlib import Path
import sys,os,zipfile,hashlib,json,re,csv,math,datetime as dt,gzip
from collections import Counter,defaultdict
import numpy as np,pandas as pd,torch
from scipy.special import expit,logit
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe_phase1b_20261219';A=P.parent/'gate_hierarchical_moe';sys.path.insert(0,str(A));from decimal_midpoint import DecimalMidpoint
R=P/'results';R.mkdir(exist_ok=True);ARMS=('affine_real','affine_neutral','nonlinear_real','nonlinear_neutral');issues=[];verified={};torch.set_num_threads(1)
with zipfile.ZipFile(B/'phase1b_review.zip') as z: manifest={x['path']:x for x in json.loads(z.read('MANIFEST.json'))}
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def check(path):
 rel=str(path.relative_to(B));item=manifest.get(rel)
 if not item:issues.append('not_in_archive_manifest '+rel);return
 digest=sha(path);verified[rel]=digest
 if digest!=item['sha256']:raise ValueError('hash mismatch '+rel)
def save(name,rows):pd.DataFrame(rows).to_csv(R/name,index=False)
for name in ('RUN_MANIFEST.json','gate_training.py','pilot_pipeline.py','report_phase1b.py','phase1b.py','review/metrics.csv','review/daily_returns.csv'):
 check(B/name)
print('START_CONVERGENCE',flush=True)
pattern=re.compile(r'TRAIN_EPOCH (\S+) seed (\d+) epoch (\d+) training_loss (\S+) validation_loss (\S+) best (\S+) best_epoch (\d+) seconds (\S+)');events={};duplicates=0
for line in (B/'logs/production.log').read_text().splitlines():
 m=pattern.search(line)
 if not m:continue
 path,seed,epoch,tr,va,best,bepoch,seconds=m.groups();q=re.search(r'fold(\d+)_seed(\d+)/budget(\d+)/(\w+)\.pt$',path)
 if not q:continue
 fold,s,budget,arm=q.groups();key=(int(fold),int(seed),int(budget),arm,int(epoch));rec={'fold':int(fold),'seed':int(seed),'budget':int(budget),'arm':arm,'epoch':int(epoch),'training_loss':float(tr),'validation_loss':float(va),'best':float(best),'logged_best_epoch':int(bepoch),'seconds':float(seconds)}
 if key in events:
  duplicates+=1
  if any(events[key][k]!=rec[k] for k in ('training_loss','validation_loss','best','logged_best_epoch')):issues.append('conflicting_epoch_event '+str(key))
 else:events[key]=rec
fits=[]
for fold in (1,2,3):
 for seed in (42,43,44):
  for budget in (50,300):
   p=B/f'runs/fold{fold}_seed{seed}/budget{budget}'
   for arm in ARMS:
    for suffix in ('.pt','_best.pt'):check(p/(arm+suffix))
    obj=torch.load(p/(arm+'.pt'),map_location='cpu',weights_only=False);best=torch.load(p/(arm+'_best.pt'),map_location='cpu',weights_only=False);s=obj['state'];assert s['best_epoch']==best['epoch'] and abs(s['best']-best['loss'])<1e-10;assert all(torch.equal(s['best_state'][k],best['model'][k]) for k in best['model']);assert len(s['history'])==s['epoch'];history=s['history'];h50=min(history[:50]) if len(history)>=50 else None
    if (fold,seed,budget,arm,s['epoch']) not in events:issues.append('missing_final_epoch_log '+str((fold,seed,budget,arm,s['epoch'])))
    fits.append({'fold':fold,'seed':seed,'budget':budget,'arm':arm,'selected_epoch':s['best_epoch'],'stopping_epoch':s['epoch'],'selected_validation_loss':s['best'],'validation_improvement_after_50':h50-s['best'] if h50 is not None else None,'patience_stop':s['bad'] >= (6 if budget==50 else 20),'cap_hit':s['epoch']==budget,'checkpoint_sha256':verified[str((p/(arm+'_best.pt')).relative_to(B))],'gradients':'not recorded','initialization_shuffle_hashes':'not recorded; seeded implementation only'})
assert len(fits)==72
save('fit_summary.csv',fits)
with gzip.open(R/'epoch_history.csv.gz','wt',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(next(iter(events.values()))));w.writeheader();w.writerows(events[k] for k in sorted(events))
print('FITS',len(fits),'EPOCHS',len(events),'DUPLICATES',duplicates,flush=True)
# E outcomes and signal diagnostics: one shared join per fit group.
metrics=[];reliability=[];daily=[];weight_rows=[];overlap=[];join_counts=[]
spec=json.loads((A/'split_manifest.json').read_text())
for fold in (1,2,3):
 end=int(pd.Timestamp(spec['folds'][fold-1]['E'][1]).timestamp()*1000)
 for seed in (42,43,44):
  outcome=np.load(B/f'results/outcomes/fold{fold}_seed{seed}.npz');ot=outcome['timestamp'];assert np.all(np.diff(ot)>0);obs=outcome['label_observed'];y=outcome['outcome'];hit=np.isin(y,[1,2]);strict=outcome['strict_bounded'];assert np.array_equal(strict,ot+600200<end)
  base=json.loads((A/f'runs/phase1/fold{fold}_seed{seed}/transforms.json').read_text());cut=base['training_hit_prevalence'];bc=base['breakout_calibration']
  for budget in (50,300):
   p=B/f'runs/fold{fold}_seed{seed}/budget{budget}';check(p/'shared_predictions.npz');common=np.load(p/'shared_predictions.npz');ts=common['timestamp'];assert np.all(np.diff(ts)>0);ix=np.searchsorted(ts,ot);assert (ix<len(ts)).all() and np.array_equal(ts[ix],ot);b=common['b'][ix].astype(float);trend=common['trend'][ix].astype(float);reversion=common['reversion'][ix].astype(float);assert np.array_equal(common['observed'][ix],obs) and np.array_equal(common['hit'][ix],hit) and np.array_equal(common['up'][ix],(y==1).astype('float32'));bcali=expit(bc['slope']*logit(np.clip(b,1e-12,1-1e-12))+bc['intercept']);preds={};join_counts.append({'fold':fold,'seed':seed,'budget':budget,'eligible_e':len(ot),'observed':int(obs.sum()),'hits':int((hit&obs).sum()),'strict_observed':int((strict&obs).sum()),'censored':int((~obs).sum())})
   for arm in ARMS:
    path=p/(arm+'_forecast.npz');calpath=p/(arm+'_calibration.json');check(path);check(calpath);z=np.load(path);assert np.array_equal(z['timestamp'],ts);w=z['weight'][ix].astype(float);d=z['direction'][ix].astype(float);dc=z['calibrated_direction'][ix].astype(float);c=json.loads(calpath.read_text());expected=expit(c['slope']*logit(np.clip(d,1e-12,1-1e-12))+c['intercept']);err=float(np.max(np.abs(expected-dc)));mix=w*trend+(1-w)*(reversion if arm.endswith('_real') else .5);mixerr=float(np.max(np.abs(mix-d)));
    if err>2e-7 or mixerr>2e-7:issues.append('forecast_arithmetic '+str((fold,seed,budget,arm,err,mixerr)))
    weight_rows.append(dict(fold=fold,seed=seed,budget=budget,arm=arm,n=len(w),minimum=float(w.min()),q05=float(np.quantile(w,.05)),median=float(np.median(w)),mean=float(w.mean()),q95=float(np.quantile(w,.95)),maximum=float(w.max()),mean_abs_deviation_from_half=float(np.mean(abs(w-.5))),calibration_max_error=err,mixture_max_error=mixerr));preds[arm]=(d,dc)
   for mode in ('raw','calibrated'):
    bp=b if mode=='raw' else bcali;actions={}
    for arm in ARMS:
     direction=preds[arm][0 if mode=='raw' else 1];actions[arm]=np.where((bp>=cut)&(direction>=.55),1,np.where((bp>=cut)&(direction<=.45),-1,0));
     for bounded in (False,True):
      use=obs&(strict if bounded else True);hs=use&hit;di=direction[hs];u=(y[hs]==1).astype(float);dl=-(u*np.log(np.clip(di,1e-12,1))+(1-u)*np.log(np.clip(1-di,1e-12,1)));di_all=direction[use];joint=np.column_stack((bp[use]*di_all,bp[use]*(1-di_all),1-bp[use]));idx=np.where(y[use]==1,0,np.where(y[use]==2,1,2));jl=-np.log(np.clip(joint[np.arange(len(idx)),idx],1e-12,1));assert np.allclose(joint.sum(1),1,atol=1e-7)
      metrics.append(dict(fold=fold,seed=seed,budget=budget,arm=arm,replay=mode,strict_bounded=bounded,n_observed=int(use.sum()),n_hits=int(hs.sum()),direction_log_loss=float(dl.mean()) if len(dl) else None,direction_brier=float(np.mean((di-u)**2)) if len(di) else None,direction_accuracy=float(np.mean((di>=.5)==u)) if len(di) else None,joint_log_loss=float(jl.mean()) if len(jl) else None))
      if not bounded:
       for typ,pred,target in (('hit',bp[use],hit[use].astype(float)),('direction',di,u)):
        bins=np.minimum((pred*10).astype(int),9)
        for k in range(10):
         q=bins==k;reliability.append(dict(fold=fold,seed=seed,budget=budget,arm=arm,replay=mode,kind=typ,bin=k,count=int(q.sum()),mean_prediction=float(pred[q].mean()) if q.any() else None,observed_fraction=float(target[q].mean()) if q.any() else None))
    for arch in ('affine','nonlinear'):
     x=actions[arch+'_real'];z=actions[arch+'_neutral'];overlap.append(dict(fold=fold,seed=seed,budget=budget,replay=mode,architecture=arch,n=len(x),same_side=int(((x==z)&(x!=0)).sum()),opposite=int((x*z==-1).sum()),real_only=int(((x!=0)&(z==0)).sum()),neutral_only=int(((x==0)&(z!=0)).sum()),both_abstain=int(((x==0)&(z==0)).sum())))
     for bounded in (False,True):
      use=obs&(strict if bounded else True);hs=use&hit;dr=preds[arch+'_real'][0 if mode=='raw' else 1];dn=preds[arch+'_neutral'][0 if mode=='raw' else 1];uu=(y==1).astype(float)
      day_index=ot//86400000;unique,di=np.unique(day_index,return_inverse=True);observed_by=np.bincount(di[use],minlength=len(unique));hit_by=np.bincount(di[hs],minlength=len(unique))
      yy=uu[hs];rr=dr[hs];nn=dn[hs];loss_r=-(yy*np.log(np.clip(rr,1e-12,1))+(1-yy)*np.log(np.clip(1-rr,1e-12,1)));loss_n=-(yy*np.log(np.clip(nn,1e-12,1))+(1-yy)*np.log(np.clip(1-nn,1e-12,1)));delta=np.bincount(di[hs],weights=loss_r-loss_n,minlength=len(unique))
      for j,day in enumerate(unique):
       daily.append(dict(fold=fold,seed=seed,budget=budget,replay=mode,architecture=arch,strict_bounded=bounded,utc_day=str(dt.date(1970,1,1)+dt.timedelta(days=int(day))),observed=int(observed_by[j]),hits=int(hit_by[j]),direction_real_minus_neutral_loss_sum=float(delta[j]),joint_real_minus_neutral_loss_sum=float(delta[j])))
   print('FORECAST_CHECK',fold,seed,budget,len(ot),flush=True)
save('forecast_metrics.csv',metrics);save('reliability.csv',reliability);save('weights.csv',weight_rows);save('signal_overlap.csv',overlap);save('outcome_coverage.csv',join_counts);save('daily_paired_loss.csv',daily)
print('FORECASTS_COMPLETE',flush=True)
