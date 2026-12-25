"""Independent bounded slow scan of training-origin first-hit labels."""
import json,os
from datetime import datetime
import numpy as np
from inputs4a import ROOT,EX
from feature_stage4a import MONTHS,sha,atomic
from training_labels4a import training_labels,PURGE
from grid4a import Grid
from decimal4a import DecimalMidpoint

def ms(v):return int(datetime.fromisoformat(v.replace('Z','+00:00')).timestamp()*1000)

def first_hit(prices,t,decimal):
 p=np.asarray(prices,dtype=np.float64)
 if p.shape!=(6002,) or not np.isfinite(p[1]) or p[1]<=0:return None
 a=float(p[1]);upper=a*1.005;lower=a*.995
 for i in range(2,6002):
  x=float(p[i])
  if not np.isfinite(x) or x<=0:return None
  tol=8*np.finfo(float).eps*max(a,x)
  if abs(x-upper)<=tol or abs(x-lower)<=tol:
   direction=decimal.direction(int(t+100),int(t+i*100))
  else:direction=int(x>upper)-int(x<lower)
  if direction:return 1 if direction>0 else 2
 return 0

def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('label audit requires guard')
 split=EX/'gate_hierarchical_moe/split_manifest.json'
 if sha(split)!='cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f':raise ValueError('split identity')
 support=ROOT/'supervised_support.json'
 if json.loads(support.read_text()).get('status')!='pass':raise ValueError('supervised support prerequisite')
 folds=json.loads(split.read_text())['folds'];rng=np.random.default_rng(20261219);grid=Grid();decimal=DecimalMidpoint();records=[]
 for fold in (1,2,3):
  ts=[]
  for month in MONTHS:
   if int(month[:4])>=2022+fold:break
   p=ROOT/'features'/f'{month}.npz';receipt=json.loads((ROOT/'features'/f'{month}.json').read_text())
   if sha(p)!=receipt['sha256']:raise ValueError('feature artifact mismatch')
   with np.load(p,allow_pickle=False) as z:ts.append(z['selected_timestamp'])
  t=np.concatenate(ts);f=folds[fold-1];e_start=ms(f['E'][0]);lo=ms(f['A'][0]);lab=training_labels(t,lo,e_start,e_start);t=lab['timestamp'];observed=lab['observed'];outcome=lab['outcome'];allowed=np.zeros(len(t),bool)
  for name in ('A','B'):
   a,b=map(ms,f[name]);cut=a+(b-a)*85//100
   for left,right in ((a,cut),(cut,b)):allowed|=(t>=left)&(t+PURGE<right)
  pool=np.flatnonzero(allowed)
  if len(pool)<256:raise ValueError('insufficient label audit pool')
  groups=[pool[observed[pool]&(outcome[pool]==v)] for v in (0,1,2)]+[pool[~observed[pool]]];chosen=[]
  for group in groups:
   if len(group):chosen.extend(rng.choice(group,size=min(48,len(group)),replace=False).tolist())
  chosen=set(chosen);remaining=np.array([i for i in pool if int(i) not in chosen],dtype=np.int64)
  if len(chosen)<256:chosen.update(rng.choice(remaining,size=256-len(chosen),replace=False).tolist())
  chosen=sorted(chosen);categories={'upper':0,'lower':0,'neither':0,'censored':0}
  for i in chosen:
   origin=int(t[i]);prices=grid.read(origin,origin+600200);answer=first_hit(prices,origin,decimal)
   if (answer is not None)!=bool(observed[i]) or (answer is not None and answer!=int(outcome[i])):raise ValueError('independent label mismatch fold '+str(fold)+' origin '+str(origin))
   categories['censored' if answer is None else ('neither','upper','lower')[answer]]+=1
  records.append({'fold':fold,'checked':len(chosen),'categories':categories,'prefix_sha256':lab['prefix_sha256']})
  print(json.dumps({'phase':'independent_label_audit','verified_folds':len(records),'fold':fold,'checked':len(chosen)}),flush=True)
 result={'status':'pass','protocol_sha256':'8f422d91eca742caee652eab42391f29339bf7aa746b5eb6b391c3319c01b664','supervised_support_sha256':sha(support),'records':records,'E_outcome_columns_read':False}
 atomic('label_audit.json',result);return result
