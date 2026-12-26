"""Post-lock predictive cohorts and head-level evidence, stored as aggregates."""
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
import scope6a
import numpy as np
import predictive6a,production6a,runtime6a,store6a
from registry6a import POLICIES
ROOT=Path(__file__).resolve().parents[2];B=scope6a.parent5b(ROOT)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(1048576),b''):h.update(x)
 return h.hexdigest()
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design,config=production6a.configuration();lock=ROOT/'receipts/ACCOUNT_LOCK.json';score=ROOT/'receipts/SCORING_VERIFIED.json';l=json.loads(lock.read_text());sr=json.loads(score.read_text())
 if l.get('status')!=scope6a.status('pass_all_45_accounts_locked') or sr.get('status')!=scope6a.status('pass_post_lock_scoring') or sr.get('account_lock_sha256')!=sha(lock):raise ValueError('post-lock scoring required')
 binding={'design_sha256':design,'config_sha256':config,'account_lock_sha256':sha(lock),'scoring_receipt_sha256':sha(score)};folder=ROOT/'analysis/predictive_detail';prior=store6a.verify(folder,'phase6a_predictive_detail','registered',binding)
 if prior is not None:
  if prior.get('status')!=scope6a.status('pass_predictive_cohorts') or len(prior['cells'])!=9:raise ValueError('stale predictive detail')
  return prior
 parent,Upstream=runtime6a.parent(guard);cells=[]
 for fold in (1,2,3):
  ff=ROOT/'forecasts'/f'fold{fold}';fb=json.loads((ff/'binding.json').read_text());forecasts=store6a.verify_arrays(ff,'phase6a_forecast',f'fold{fold}',fb);fitpath=ROOT/'fits'/f'fold{fold}';fitb=json.loads((fitpath/'binding.json').read_text());fit=store6a.verify(fitpath,'phase6a_fit',f'fold{fold}',fitb)
  if forecasts is None or fit is None or fb.get('design_sha256')!=design or fitb.get('design_sha256')!=design or fb.get('fit_commit_sha256')!=sha(fitpath/'COMMIT.json'):raise ValueError('predictive commitment')
  t=forecasts['timestamp'];P=forecasts['probabilities'];heads=forecasts['heads'];year=2022+fold;lo=int(datetime(year,1,1,tzinfo=timezone.utc).timestamp()*1000);end=int(datetime(year+1,1,1,tzinfo=timezone.utc).timestamp()*1000)
  if end>1767225600000:raise ValueError('reserved boundary')
  labels=parent.labels(t,lo,end,end);ts=labels['timestamp'];pos=np.searchsorted(t,ts)
  if not np.array_equal(ts,t[t+600200<end]) or not np.array_equal(t[pos],ts):raise ValueError('score cohort clock')
  obs=labels['observed'];out=labels['outcome'];all_hits=obs&np.isin(out,[1,2]);y=(out==1).astype(float);breakouts={}
  for seed in (42,43,44):
   key=Upstream(fold,seed,seed,'X1','A');pin=parent.pin(key,'forecasts');v=parent.evaluation(key);old=B/'forecasts'/f'fold{fold}_e{seed}';oldbind=json.loads((old/'binding.json').read_text());cm=json.loads((old/'COMMIT.json').read_text())
   if pin!=oldbind['parent_forecast_commit_sha256'] or cm['arrays_sha256']!=sha(old/'arrays.npz') or cm['binding_sha256']!=sha(old/'binding.json') or not np.array_equal(t,v.t):raise ValueError('breakout binding')
   breakouts[seed]=v.b[pos]
  intersection=np.logical_and.reduce([breakouts[x]>=.2 for x in (42,43,44)]);signals=[];times=[]
  for month in range(1,13):
   name=f'{year:04d}-{month:02d}';path=B/'features'/f'{name}.npz';rec=json.loads((B/'receipts/features'/f'{name}.json').read_text())
   if rec['output_sha256']!=sha(path) or fb['monthly_signal_sha256'][month-1]!=rec['output_sha256']:raise ValueError('signal commitment')
   with np.load(path,allow_pickle=False) as z:times.append(z['timestamp']);signals.append(z[f'signal_fold{fold}'])
  if not np.array_equal(np.concatenate(times),t):raise ValueError('signal clock')
  active=np.concatenate(signals)[pos]!=0;pp=P[pos];headset=heads[pos]
  for seed in (42,43,44):
   if guard() is not True:raise RuntimeError('lost resource guard')
   screened=breakouts[seed]>=.2;scopes={'all_observed_hits':all_hits,'screened_hits':all_hits&screened,'all_three_screens':all_hits&intersection};mix={name:predictive6a.summarize(pp,mask,y) for name,mask in scopes.items()};head=[]
   for policy in POLICIES:
    index={'G':0,'GC':0,'H':1,'S':2,'P':3}[policy];values=headset[:,index,:]
    if policy=='GC':values=.5+float(fit['alpha']['alpha'])*(values-.5)
    for expert in range(6):
     for scope,mask in (('all_active_hits',all_hits&active[:,expert]),('screened_active_hits',all_hits&screened&active[:,expert])):
      head.append({'policy':policy,'expert':expert+1,'scope':scope,'score':predictive6a.summarize(values[:,expert],mask,y)[0]})
   calls={name:predictive6a.classification(pp[:,j],all_hits&screened,y) for j,name in enumerate(POLICIES)};known=obs;truth=np.isin(out,[1,2]);tp=int(np.count_nonzero(known&truth&screened));fp=int(np.count_nonzero(known&~truth&screened));fn=int(np.count_nonzero(known&truth&~screened));precision=tp/(tp+fp) if tp+fp else None;recall=tp/(tp+fn) if tp+fn else None;f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None
   cells.append({'fold':fold,'seed':seed,'mixture_scopes':mix,'head_active_slices':head,'directional_classification':calls,'breakout_classifier':{'observed':int(known.sum()),'true_positive':tp,'false_positive':fp,'false_negative':fn,'precision':precision,'recall':recall,'f1':f1},'references':{'log_loss_0_5':float(np.log(2.)),'brier_0_5':.25}});print(json.dumps({'stage':'predictive_cohorts','fold':fold,'seed':seed}),flush=True)
  parent._label_unchanged()
 if len(cells)!=9:raise ValueError('predictive cohort inventory')
 value={'status':scope6a.status('pass_predictive_cohorts'),'cells':cells,'limits':'All cohorts use matched observed origins; no account-availability filter is applied to predictive scores.'};store6a.commit(folder,'phase6a_predictive_detail','registered',binding,value);return store6a.verify(folder,'phase6a_predictive_detail','registered',binding)
