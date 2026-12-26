"""Registered economics and paired inference from the locked canonical panel."""
import json
from pathlib import Path
import numpy as np
import annual_lock5b,evaluation5b,fit_stage5b,models5b,store5b

def _read(p):
 p=Path(p).absolute()
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing analysis dependency')
 return json.loads(p.read_text())
def _num(v):
 v=float(v);return v if np.isfinite(v) else None
def _mean(values):
 a=np.asarray(values,dtype=float);return _num(a.mean()) if np.isfinite(a).all() else None
def _sensitivity(panel,loss_sum,loss_count,rows,seeds):
 sub=panel[rows][:,seeds,:];sh=evaluation5b.sharpe(sub,axis=0);idx={p:i for i,p in enumerate(models5b.POLICIES+('S',))};out={}
 for name,left,right in evaluation5b.CONTRASTS:
  delta=sh[:,idx[left]]-sh[:,idx[right]];out[name]=_mean(delta)
 sums=loss_sum[rows][:,seeds].sum(axis=0);counts=loss_count[rows][:,seeds].sum(axis=0)
 out['LL01']=_mean(sums/counts) if np.all(counts>0) else None
 return out
def run(root,design,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('lost resource guard')
 lock=annual_lock5b.verify(root,design,guard);marker=_read(root/'numeric/CANONICAL_COMMIT.json');path=root/'numeric/canonical.npz'
 if marker.get('schema')!='phase5b-canonical-v1' or marker.get('design_sha256')!=design or marker.get('annual_lock_sha256')!=lock['sha256'] or marker.get('canonical_sha256')!=fit_stage5b.bytes_sha(path):raise ValueError('canonical evidence mismatch')
 with np.load(path,allow_pickle=False) as z:a={k:z[k].copy() for k in z.files}
 expected={'dates','daily','extrema','selected','seeds','policies','loss_sum','loss_count','trade_count','active_days','zero_days'}
 if set(a)!=expected or not np.array_equal(a['seeds'],[42,43,44]) or not np.array_equal(a['policies'],models5b.POLICIES):raise ValueError('canonical axes')
 d=a['daily'];ext=a['extrema'];sel=a['selected'];evaluation5b.validate(a['dates'],d,ext,sel);annual=[]
 for year,band in enumerate(evaluation5b.PARTS):
  returns=evaluation5b.annual_returns(d[band]);sharpes=evaluation5b.sharpe(d[band],axis=0)
  for j,policy in enumerate(models5b.POLICIES):
   rows=[]
   for e,seed in enumerate((42,43,44)):
    rows.append({'seed':seed,'gross_return':_num(returns[e,j]),'sharpe':_num(sharpes[e,j]),'max_drawdown':_num(ext[year,e,j,3]),'turnover':_num(ext[year,e,j,4]),'trades':int(a['trade_count'][year,e,j]),'active_days':int(a['active_days'][year,e,j]),'zero_return_days':int(a['zero_days'][year,e,j])})
   annual.append({'year':2023+year,'policy':policy,'seeds':rows,'mean_gross_return':_mean(returns[:,j]),'mean_sharpe':_mean(sharpes[:,j]),'defined_sharpes':int(np.isfinite(sharpes[:,j]).sum()),'mean_max_drawdown':_mean(ext[year,:,j,3]),'mean_turnover':_mean(ext[year,:,j,4])})
  source=next(row for row in annual if row['year']==2023+year and row['policy']==models5b.POLICIES[int(sel[year])])
  annual.append({**source,'policy':'S','selected_expert':int(sel[year])+1})
 sd,se=evaluation5b.alias(d,ext,sel);panel=np.concatenate((d,sd[:,:,None]),axis=2);epanel=np.concatenate((ext,se[:,:,None,:]),axis=2);linked=evaluation5b.linked(panel,epanel);linked_rows=[]
 for j,policy in enumerate(models5b.POLICIES+('S',)):
  seeds=[{'seed':42+i,**{name:_num(value[i,j]) for name,value in linked.items()}} for i in range(3)]
  linked_rows.append({'policy':policy,'seeds':seeds,'mean':{name:_mean(value[:,j]) for name,value in linked.items()},'defined_sharpes':int(np.isfinite(linked['sharpe'][:,j]).sum())})
 intervals=evaluation5b.inference(d,ext,sel,a['loss_sum'],a['loss_count'],guard)
 if len(intervals)!=33 or len({(x['contrast'],x['block_days']) for x in intervals})!=33 or any(x['valid']+x['undefined']!=5000 for x in intervals):raise ValueError('statistical interval inventory')
 allrows=np.arange(1096);sensitivity={}
 for year,band in enumerate(evaluation5b.PARTS):
  keep=np.ones(1096,bool);keep[band]=False;sensitivity['without_'+str(2023+year)]=_sensitivity(panel,a['loss_sum'],a['loss_count'],allrows[keep],np.arange(3))
 for seed in range(3):sensitivity['without_seed_'+str(42+seed)]=_sensitivity(panel,a['loss_sum'],a['loss_count'],allrows,np.array([i for i in range(3) if i!=seed]))
 value={'status':'pass_registered_analysis','annual':annual,'linked':linked_rows,'intervals':intervals,'sensitivity':sensitivity,'selected_experts':(sel+1).tolist(),'annual_account_count':126,'linked_account_count':42,'daily_return_count':46032,'primary_contrast':'SH01','primary_interval_block_days':7,'bootstrap_attempts_per_record':5000,'canonical_sha256':marker['canonical_sha256'],'annual_lock_sha256':lock['sha256']}
 binding={'design_sha256':design,'annual_lock_sha256':lock['sha256'],'canonical_sha256':marker['canonical_sha256']};folder=root/'analysis/registered';prior=store5b.verify(folder,'registered_analysis','phase5b',binding)
 if prior is None:
  if guard() is not True:raise RuntimeError('lost resource guard')
  store5b.commit(folder,'registered_analysis','phase5b',binding,value);prior=store5b.verify(folder,'registered_analysis','phase5b',binding)
 if prior!=value:raise ValueError('registered analysis changed')
 return value
