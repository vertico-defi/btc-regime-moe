"""Unlock bounded evaluation outcome scoring only after all account locks."""
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
import scope6a
import numpy as np
import production6a,runtime6a,store6a
from registry6a import POLICIES
ROOT=Path(__file__).resolve().parents[2];B=scope6a.parent5b(ROOT)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(1048576),b''):h.update(x)
 return h.hexdigest()
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design,config=production6a.configuration();lock=ROOT/'receipts/ACCOUNT_LOCK.json';r=json.loads(lock.read_text());cf=ROOT/'numeric/canonical';cb=json.loads((cf/'binding.json').read_text());canonical=store6a.verify_arrays(cf,'phase6a_canonical','canonical',cb)
 if r.get('status')!=scope6a.status('pass_all_45_accounts_locked') or r.get('design_sha256')!=design or r.get('config_sha256')!=config or r.get('canonical_commit_sha256')!=sha(cf/'COMMIT.json') or canonical is None:raise ValueError('all account locks required before scoring')
 existing=ROOT/'receipts/SCORING_VERIFIED.json'
 if existing.exists():
  v=json.loads(existing.read_text());folder=ROOT/'numeric/scoring';binding={'design_sha256':design,'config_sha256':config,'account_lock_sha256':sha(lock),'scope':'bounded_pre_2026_post_account_lock','policy_order':list(POLICIES)};prior=store6a.verify_arrays(folder,'phase6a_scoring','scoring',binding)
  if v.get('status')!=scope6a.status('pass_post_lock_scoring') or v.get('account_lock_sha256')!=sha(lock) or v.get('scoring_commit_sha256')!=sha(folder/'COMMIT.json') or prior is None:raise ValueError('stale committed scoring')
  return v
 parent,Upstream=runtime6a.parent(guard);loss=np.zeros((1096,3,5));brier=np.zeros_like(loss);joint=np.zeros_like(loss);counts=np.zeros((1096,3),dtype=np.int64);joint_count=np.zeros_like(counts);bounds=(0,365,731,1096);summary=[]
 for fold in (1,2,3):
  folder=ROOT/'forecasts'/f'fold{fold}';fb=json.loads((folder/'binding.json').read_text());pred=store6a.verify_arrays(folder,'phase6a_forecast',f'fold{fold}',fb)
  if pred is None or fb.get('design_sha256')!=design or fb.get('policy_order')!=list(POLICIES):raise ValueError('forecast commitment')
  t=pred['timestamp'];p=pred['probabilities'];lo=int(datetime(2022+fold,1,1,tzinfo=timezone.utc).timestamp()*1000);end=int(datetime(2023+fold,1,1,tzinfo=timezone.utc).timestamp()*1000)
  if end>1767225600000:raise ValueError('reserved evaluation boundary')
  labels=parent.labels(t,lo,end,end);ts=np.asarray(labels['timestamp']);pos=np.searchsorted(t,ts)
  if not np.array_equal(ts,t[t+600200<end]) or not np.array_equal(t[pos],ts):raise ValueError('bounded scoring clock')
  y=np.asarray(labels['outcome']);obs=np.asarray(labels['observed']);days=((ts-lo)//86400000).astype(int);n=bounds[fold]-bounds[fold-1]
  if np.any((days<0)|(days>=n)):raise ValueError('scoring day')
  for seed in (42,43,44):
   if guard() is not True:raise RuntimeError('lost resource guard')
   key=Upstream(fold,seed,seed,'X1','A');pin=parent.pin(key,'forecasts');v=parent.evaluation(key);b=v.b
   old=B/'forecasts'/f'fold{fold}_e{seed}';oldbind=json.loads((old/'binding.json').read_text());oldcommit=json.loads((old/'COMMIT.json').read_text())
   if pin!=oldbind['parent_forecast_commit_sha256'] or sha(old/'arrays.npz')!=oldcommit['arrays_sha256'] or sha(old/'binding.json')!=oldcommit['binding_sha256'] or not np.array_equal(t,v.t):raise ValueError('scoring breakout commitment')
   screen=b[pos]>=.2;hit=obs&np.isin(y,(1,2))&screen;known=obs&screen;target=(y[hit]==1).astype(float);pp=np.clip(p[pos][hit],1e-12,1-1e-12);ll=-(target[:,None]*np.log(pp)+(1-target[:,None])*np.log1p(-pp));br=(p[pos][hit]-target[:,None])**2;day=days[hit];sl=slice(bounds[fold-1],bounds[fold]);counts[sl,seed-42]=np.bincount(day,minlength=n);known_y=y[known];jj=np.where(known_y==1,0,np.where(known_y==2,1,2));pr=p[pos][known];bk=b[pos][known];jp=np.stack((bk[:,None]*pr,bk[:,None]*(1-pr),np.broadcast_to((1-bk)[:,None],pr.shape)),axis=-1);jloss=-np.log(np.clip(np.take_along_axis(jp,np.broadcast_to(jj[:,None,None],(len(jj),5,1)),axis=2)[:,:,0],1e-12,1));joint_count[sl,seed-42]=np.bincount(days[known],minlength=n);details=[]
   for k,name in enumerate(POLICIES):
    loss[sl,seed-42,k]=np.bincount(day,weights=ll[:,k],minlength=n);brier[sl,seed-42,k]=np.bincount(day,weights=br[:,k],minlength=n);joint[sl,seed-42,k]=np.bincount(days[known],weights=jloss[:,k],minlength=n);prob=p[pos][hit,k];bins=[]
    for i in range(10):
     sel=(prob>=i/10)&((prob<(i+1)/10) if i<9 else (prob<=1));bins.append({'count':int(sel.sum()),'probability_sum':float(prob[sel].sum()),'upper_count':int(target[sel].sum())})
    call=np.where(prob>=.55,1,np.where(prob<=.45,-1,0));details.append({'policy':name,'exact_ties':int(np.count_nonzero(prob==.5)),'near_ties_1e-12':int(np.count_nonzero(abs(prob-.5)<=1e-12)),'long_correct':int(np.count_nonzero((call==1)&(target==1))),'long_incorrect':int(np.count_nonzero((call==1)&(target==0))),'short_correct':int(np.count_nonzero((call==-1)&(target==0))),'short_incorrect':int(np.count_nonzero((call==-1)&(target==1))),'abstentions':int(np.count_nonzero(call==0)),'reliability':bins})
   summary.append({'fold':fold,'seed':seed,'eligible':len(ts),'observed_hits':int(np.count_nonzero(obs&np.isin(y,(1,2)))),'screened_hits':int(hit.sum()),'screened_known':int(known.sum()),'unknown':int(np.count_nonzero(~obs)),'policies':details});print(json.dumps({'stage':'post_lock_scoring','fold':fold,'seed':seed,'screened_hits':int(hit.sum())}),flush=True)
  parent._label_unchanged()
 binding={'design_sha256':design,'config_sha256':config,'account_lock_sha256':sha(lock),'scope':'bounded_pre_2026_post_account_lock','policy_order':list(POLICIES)};folder=ROOT/'numeric/scoring';arrays={'loss_sum':loss,'brier_sum':brier,'joint_loss_sum':joint,'hit_count':counts,'joint_count':joint_count};old=store6a.verify_arrays(folder,'phase6a_scoring','scoring',binding)
 if old is None:store6a.commit_arrays(folder,'phase6a_scoring','scoring',binding,arrays,compress=True);old=store6a.verify_arrays(folder,'phase6a_scoring','scoring',binding)
 if set(old)!=set(arrays) or any(not np.array_equal(old[k],arrays[k]) for k in arrays):raise ValueError('scoring recovery mismatch')
 value={'status':scope6a.status('pass_post_lock_scoring'),'design_sha256':design,'account_lock_sha256':sha(lock),'scoring_commit_sha256':sha(folder/'COMMIT.json'),'cells':summary};store6a.put_once(ROOT/'receipts/SCORING_VERIFIED.json',store6a.encode(value));return value
