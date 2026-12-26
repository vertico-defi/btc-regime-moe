"""Post-lock retrospective scoring on bounded inherited evaluation labels."""
import json
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import scope5c
import bridge5c,freeze5c,numerics5c,parent_audit5c as auth,parent_accounts5c,production5c,store5c
def run(root,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 design=freeze5c.verify(root);config_sha=production5c.config(root,design);lock=root/'receipts/ACCOUNT_LOCK.json';locked=json.loads(lock.read_text());cf=root/'numeric/canonical';cb=json.loads((cf/'binding.json').read_text());canonical=store5c.verify_arrays(cf,'phase5c_canonical','canonical',cb)
 if locked.get('status')!='pass_all_account_lock' or locked.get('design_sha256')!=design or locked.get('canonical_commit_sha256')!=auth.sha(cf/'COMMIT.json') or canonical is None:raise ValueError('all accounts must be locked before scoring')
 parent=bridge5c.open_parent(root,guard);loss=np.zeros((1096,3,3),dtype=np.float64);brier=np.zeros_like(loss);joint=np.zeros_like(loss);counts=np.zeros((1096,3),dtype=np.int64);joint_counts=np.zeros_like(counts);bounds=(0,365,731,1096);summary=[]
 for fold in (1,2,3):
  lo=int(datetime(2022+fold,1,1,tzinfo=timezone.utc).timestamp()*1000);end=int(datetime(2023+fold,1,1,tzinfo=timezone.utc).timestamp()*1000)
  if end>numerics5c.STOP:raise ValueError('reserved evaluation boundary')
  _,_,wp=parent_accounts5c.unit(scope5c.parent(root)/'models'/f'fold{fold}'/'K6','allocator',f'fold{fold}_K6');w=np.asarray(json.loads(wp.read_text())['weights'],dtype=np.float64)
  labels=None
  for seed in (42,43,44):
   if guard() is not True:raise RuntimeError('lost resource guard')
   folder=scope5c.parent(root)/'forecasts'/f'fold{fold}_e{seed}';_,_,p=parent_accounts5c.unit(folder,'evaluation_forecast',f'fold{fold}_e{seed}')
   with np.load(p,allow_pickle=False) as z:t=z['timestamp'];f=z['experts'];b=z['breakout'];old=z['policies'][:,10]
   if labels is None:
    labels=parent.labels(t,lo,end,end);ts=np.asarray(labels['timestamp']);pos=np.searchsorted(t,ts)
    if ts.dtype!=np.int64 or not np.array_equal(ts,t[t+600200<end]) or np.any(pos>=len(t)) or not np.array_equal(t[pos],ts):raise ValueError('bounded label clock')
   else:
    if not np.array_equal(t[pos],ts):raise ValueError('seed label alignment')
   out,_=numerics5c.probabilities(f,w,b,old);y=np.asarray(labels['outcome']);obs=np.asarray(labels['observed']);screen=b[pos]>=.2;hit=obs&np.isin(y,(1,2))&screen;known=obs&screen;days=((ts-lo)//86400000).astype(int);n=bounds[fold]-bounds[fold-1]
   if np.any((days<0)|(days>=n)):raise ValueError('scoring calendar')
   yy=(y[hit]==1).astype(float);pp=np.clip(out[pos][hit],1e-12,1-1e-12);ll=-(yy[:,None]*np.log(pp)+(1-yy[:,None])*np.log1p(-pp));br=np.square(out[pos][hit]-yy[:,None]);day=days[hit];sl=slice(bounds[fold-1],bounds[fold]);counts[sl,seed-42]=np.bincount(day,minlength=n)
   known_y=y[known];jj=np.where(known_y==1,0,np.where(known_y==2,1,2));pknown=out[pos][known];bk=b[pos][known];jp=np.stack((bk[:,None]*pknown,bk[:,None]*(1-pknown),np.broadcast_to((1-bk)[:,None],pknown.shape)),axis=-1);jloss=-np.log(np.clip(np.take_along_axis(jp,np.broadcast_to(jj[:,None,None],(len(jj),3,1)),axis=2)[:,:,0],1e-12,1));joint_counts[sl,seed-42]=np.bincount(days[known],minlength=n)
   for k in range(3):
    loss[sl,seed-42,k]=np.bincount(day,weights=ll[:,k],minlength=n);brier[sl,seed-42,k]=np.bincount(day,weights=br[:,k],minlength=n);joint[sl,seed-42,k]=np.bincount(days[known],weights=jloss[:,k],minlength=n)
   bins=[]
   for k,name in enumerate(numerics5c.POLICIES):
    q=out[pos][hit,k];parts=[]
    for j in range(10):
     mask=(q>=j/10)&((q<(j+1)/10) if j<9 else (q<=1));parts.append({'count':int(mask.sum()),'probability_sum':float(q[mask].sum()),'upper_count':int(yy[mask].sum())})
    bins.append({'policy':name,'bins':parts,'ties':int(np.count_nonzero(q==.5))})
   old_folder=scope5c.parent(root)/'numeric/ll01'/f'fold{fold}_e{seed}';_,_,oldp=parent_accounts5c.unit(old_folder,'LL01_daily',f'fold{fold}_e{seed}_K6_p20')
   with np.load(oldp,allow_pickle=False) as z:
    if not np.array_equal(z['count'],counts[sl,seed-42]) or not np.allclose(z['loss_difference_sum'],loss[sl,seed-42,2]-loss[sl,seed-42,0],rtol=0,atol=1e-10):raise ValueError('inherited predictive positive control')
   summary.append({'fold':fold,'seed':seed,'eligible':len(ts),'unknown':int((~obs).sum()),'known_neither':int(np.count_nonzero(obs&(y==0))),'screened_hits':int(hit.sum()),'screened_known':int(known.sum()),'reliability':bins})
  parent._label_unchanged()
 binding={'design_sha256':design,'config_sha256':config_sha,'account_lock_sha256':auth.sha(lock),'scope':'bounded_pre_2026_post_account_lock'};folder=root/'numeric/scoring';arrays={'loss_sum':loss,'brier_sum':brier,'joint_loss_sum':joint,'hit_count':counts,'joint_count':joint_counts};old=store5c.verify_arrays(folder,'phase5c_scoring','scoring',binding)
 if old is None:store5c.commit_arrays(folder,'phase5c_scoring','scoring',binding,arrays,compress=True);old=store5c.verify_arrays(folder,'phase5c_scoring','scoring',binding)
 if set(old)!=set(arrays) or any(not np.array_equal(old[k],v) for k,v in arrays.items()):raise ValueError('scoring commitment mismatch')
 result={'status':'pass_post_lock_scoring','design_sha256':design,'account_lock_sha256':auth.sha(lock),'scoring_commit_sha256':auth.sha(folder/'COMMIT.json'),'cells':summary};store5c.put_once(root/'receipts/SCORING_VERIFIED.json',store5c.encode(result));return result
