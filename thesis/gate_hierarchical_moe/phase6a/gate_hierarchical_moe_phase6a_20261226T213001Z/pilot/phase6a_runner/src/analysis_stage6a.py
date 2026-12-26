"""Run registered economic and paired inference after the account lock."""
import hashlib,json
from pathlib import Path
import scope6a
import numpy as np
import analysis6a,production6a,store6a
from registry6a import POLICIES
ROOT=Path(__file__).resolve().parents[2]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(1048576),b''):h.update(x)
 return h.hexdigest()
def number(x):return float(x) if np.isfinite(x) else None
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design,config=production6a.configuration();lock=ROOT/'receipts/ACCOUNT_LOCK.json';score=ROOT/'receipts/SCORING_VERIFIED.json';l=json.loads(lock.read_text());sr=json.loads(score.read_text())
 if l.get('status')!=scope6a.status('pass_all_45_accounts_locked') or sr.get('status')!=scope6a.status('pass_post_lock_scoring') or sr.get('account_lock_sha256')!=sha(lock) or sr.get('design_sha256')!=design:raise ValueError('locked scoring required')
 cf=ROOT/'numeric/canonical';sf=ROOT/'numeric/scoring';cb=json.loads((cf/'binding.json').read_text());sb=json.loads((sf/'binding.json').read_text());canonical=store6a.verify_arrays(cf,'phase6a_canonical','canonical',cb);scoring=store6a.verify_arrays(sf,'phase6a_scoring','scoring',sb)
 if canonical is None or scoring is None or sha(cf/'COMMIT.json')!=l['canonical_commit_sha256'] or sha(sf/'COMMIT.json')!=sr['scoring_commit_sha256']:raise ValueError('analysis inputs changed')
 binding={'design_sha256':design,'config_sha256':config,'account_lock_sha256':sha(lock),'scoring_receipt_sha256':sha(score),'canonical_commit_sha256':sha(cf/'COMMIT.json'),'scoring_commit_sha256':sha(sf/'COMMIT.json')};folder=ROOT/'analysis/registered';prior=store6a.verify(folder,'phase6a_analysis','registered',binding)
 if prior is not None:
  if prior.get('status')!=scope6a.status('pass_registered_paired_analysis') or len(prior['intervals'])!=42:raise ValueError('stale analysis')
  return prior
 d=canonical['daily'];ext=canonical['extrema'];dates=canonical['dates'];seeds=canonical['seeds'];policies=canonical['policies']
 if not np.array_equal(dates,np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]')) or not np.array_equal(seeds,np.array([42,43,44])) or tuple(policies.tolist())!=POLICIES:raise ValueError('named canonical axes')
 linked=analysis6a.linked(d,ext);annual=[];offset=0
 for yi,n in enumerate(analysis6a.DAYS):
  block=d[offset:offset+n];sp=analysis6a.sharpe(block,axis=0);returns=np.prod(1+block,axis=0)-1
  if returns.shape!=(3,5) or np.any(abs(returns-(ext[yi,:,:,2]-1))>2e-10):raise ValueError('annual axis reconciliation')
  for si,seed in enumerate((42,43,44)):
   for pi,name in enumerate(POLICIES):annual.append({'year':2023+yi,'seed':seed,'policy':name,'gross_return':number(returns[si,pi]),'sharpe':number(sp[si,pi]),'max_drawdown':number(ext[yi,si,pi,3]),'turnover':number(ext[yi,si,pi,4])})
  offset+=n
 rows=[]
 for si,seed in enumerate((42,43,44)):
  for pi,name in enumerate(POLICIES):rows.append({'seed':seed,'policy':name,**{k:number(v[si,pi]) for k,v in linked.items()}})
 intervals=analysis6a.inference(d,scoring['loss_sum'],scoring['hit_count'],guard);value={'status':scope6a.status('pass_registered_paired_analysis'),'annual':annual,'linked':rows,'intervals':intervals,'interpretation':'paired seed differences on common calendar dates; confidence intervals are pointwise and conditional on frozen fits'}
 if len(annual)!=45 or len(rows)!=15 or len(intervals)!=42:raise ValueError('analysis inventory')
 store6a.commit(folder,'phase6a_analysis','registered',binding,value);return store6a.verify(folder,'phase6a_analysis','registered',binding)
