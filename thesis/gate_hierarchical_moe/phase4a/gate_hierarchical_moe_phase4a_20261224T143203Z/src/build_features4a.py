"""Draft month-bounded causal price/L1 feature builder; not yet wired to run."""
import hashlib,json,os
from pathlib import Path
import numpy as np
from inputs4a import ROOT,EX
from features4a import book_features,price_features
from support4a import common_mask

STOP=1767225600000

def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()

def read_projection(month):
 p=ROOT/'l1_projection'/f'{month}.json';receipt=ROOT/'l1_projection'/f'{month}.receipt.json';audit=ROOT/'l1_projection'/f'{month}.audit.json'
 r=json.loads(receipt.read_text());a=json.loads(audit.read_text())
 if r['status']!='pass_month' or a['status']!='pass_additional_sample' or digest(p)!=r['projection_sha256']:raise ValueError('unverified L1 projection')
 return json.loads(p.read_text()),r['projection_sha256']

def build_month(month,eligible_times,prior_month=None):
 rows,source_hash=read_projection(month); prior,prior_hash=(read_projection(prior_month) if prior_month else ([],None))
 prefix=prior[-30:]; combined=prefix+rows
 t=np.array([v['utc_ms'] for v in combined],dtype=np.int64)
 if not len(t) or t[-1]>=STOP or (len(t)>1 and not np.all(np.diff(t)==60000)):raise ValueError('invalid monthly clock')
 valid=np.array([bool(v['row'] and v['row']['valid'] and not v['row']['duplicate']) for v in combined])
 prices=np.full(len(t),np.nan,dtype=np.float64)
 for i,v in enumerate(combined):
  if valid[i]:
   b=v['row']['book'];prices[i]=(float(b[0])+float(b[2]))/2
 eligible_times=np.asarray(eligible_times,dtype=np.int64)
 if eligible_times.ndim!=1 or not np.all(np.diff(eligible_times)>0) or (len(eligible_times) and eligible_times[-1]>=STOP):raise ValueError('invalid historical eligible clock')
 idx=np.searchsorted(eligible_times,t); within=idx<len(eligible_times); eligible=np.zeros(len(t),dtype=bool)
 eligible[within]=eligible_times[idx[within]]==t[within]
 availability=common_mask(t,eligible,prices,valid); selected=np.flatnonzero(availability['common'] & (np.arange(len(t))>=len(prefix)))
 u=np.empty((len(selected),8));l=np.empty_like(u)
 for j,i in enumerate(selected):
  u[j]=price_features(np.log(prices[i-30:i+1]));l[j]=book_features(combined[i]['row']['book'],combined[i-1]['row']['book'])
 if not np.isfinite(u).all() or not np.isfinite(l).all():raise ValueError('nonfinite common input')
 return {'timestamp':t[len(prefix):], 'eligible':eligible[len(prefix):], 'common':availability['common'][len(prefix):], 'selected_timestamp':t[selected], 'U':u,'L':l}, {'month':month,'projection_sha256':source_hash,'previous_projection_sha256':prior_hash,'clock_rows':len(rows),'common_rows':len(selected)}
