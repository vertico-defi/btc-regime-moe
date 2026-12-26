"""Frozen annual/linked economic metrics and paired block inference."""
import json
from pathlib import Path
import numpy as np
import freeze5c,numerics5c,parent_audit5c as auth,production5c,store5c
def scalar(x):return float(x) if np.isfinite(x) else None
def sharpe(d):
 sd=float(np.std(d,ddof=1));return scalar(np.sqrt(365.)*float(np.mean(d))/sd) if sd>0 and np.ptp(d)>0 else None
def run(root,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 design=freeze5c.verify(root);config_sha=production5c.config(root,design);lock=root/'receipts/ACCOUNT_LOCK.json';sr=root/'receipts/SCORING_VERIFIED.json';srec=json.loads(sr.read_text())
 if srec.get('status')!='pass_post_lock_scoring' or srec.get('design_sha256')!=design or srec.get('account_lock_sha256')!=auth.sha(lock):raise ValueError('post-lock scoring required')
 def arrays(folder,kind,key):
  b=json.loads((folder/'binding.json').read_text());v=store5c.verify_arrays(folder,kind,key,b)
  if v is None or b.get('design_sha256')!=design or b.get('config_sha256')!=config_sha:raise ValueError('invalid analysis dependency')
  return v
 canonical=arrays(root/'numeric/canonical','phase5c_canonical','canonical');scoring=arrays(root/'numeric/scoring','phase5c_scoring','scoring');d=canonical['daily'];ext=canonical['extrema'];dates=canonical['dates']
 if d.shape!=(1096,3,3) or ext.shape!=(3,3,3,5) or not np.array_equal(canonical['seeds'],[42,43,44]) or list(canonical['policies'])!=list(numerics5c.POLICIES) or not np.array_equal(dates,np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]')):raise ValueError('canonical axes')
 bound=(0,365,731,1096);annual=[];linked=[]
 for fold in (1,2,3):
  for seed in (42,43,44):
   for j,policy in enumerate(numerics5c.POLICIES):
    values=d[bound[fold-1]:bound[fold],seed-42,j];e=ext[fold-1,seed-42,j];gross=float(np.prod(1+values)-1)
    if abs(gross-(float(e[2])-1))>2e-10:raise ValueError('annual return axis mismatch')
    annual.append({'year':2022+fold,'seed':seed,'policy':policy,'gross_return':gross,'sharpe':sharpe(values),'max_drawdown':float(e[3]),'turnover':float(e[4]),'undefined_sharpe_reason':'zero daily variance' if np.std(values,ddof=1)==0 else None})
 for seed in (42,43,44):
  for j,policy in enumerate(numerics5c.POLICIES):
   capital=peak=1.;drawdown=turnover=0.
   for e in ext[:,seed-42,j]:
    low,high,terminal,inner,turn=map(float,e);drawdown=max(drawdown,inner,1-capital*low/peak);peak=max(peak,capital*high);capital*=terminal;turnover+=turn
   gross=float(np.prod(1+d[:,seed-42,j])-1)
   if abs(gross-(capital-1))>2e-10:raise ValueError('linked compounding mismatch')
   sh=sharpe(d[:,seed-42,j]);linked.append({'seed':seed,'policy':policy,'gross_return':gross,'sharpe':sh,'max_drawdown':drawdown,'turnover':turnover,'undefined_sharpe_reason':'zero daily variance' if sh is None else None})
 intervals=numerics5c.inference(d,scoring['loss_sum'],scoring['hit_count'],guard)
 controls=json.loads((root/'receipts/POSITIVE_CONTROLS.json').read_text())
 if controls.get('status')!='pass_inherited_statistical_positive_controls':raise ValueError('inherited statistical controls missing')
 for ref in controls['linked_checks']:
  a=next(x for x in intervals if (x['window'],x['contrast'],x['block_days'],x['metric'])==('linked','T',ref['block_days'],'sharpe' if ref['metric']=='SH01' else 'log_loss'))
  for k in ('estimate','lower','upper'):
   if (a[k] is None)!=(ref[k] is None) or (a[k] is not None and abs(a[k]-ref[k])>1e-10):raise ValueError('final inherited positive control mismatch')
  if a['defined']!=ref['defined']:raise ValueError('final inherited bootstrap mask mismatch')
 binding={'design_sha256':design,'config_sha256':config_sha,'account_lock_sha256':auth.sha(lock),'scoring_receipt_sha256':auth.sha(sr),'canonical_commit_sha256':auth.sha(root/'numeric/canonical/COMMIT.json'),'scoring_commit_sha256':auth.sha(root/'numeric/scoring/COMMIT.json')};value={'status':'pass_paired_analysis','annual':annual,'linked':linked,'intervals':intervals,'interpretation':'I=K6-K6N, M=K6N-E1, T=K6-E1; intervals are paired, pointwise and conditional on fitted models and shared historical dates.'};folder=root/'analysis/registered';old=store5c.verify(folder,'phase5c_analysis','registered',binding)
 if old is None:store5c.commit(folder,'phase5c_analysis','registered',binding,value);old=store5c.verify(folder,'phase5c_analysis','registered',binding)
 if old!=value:raise ValueError('analysis commitment mismatch')
 return value
