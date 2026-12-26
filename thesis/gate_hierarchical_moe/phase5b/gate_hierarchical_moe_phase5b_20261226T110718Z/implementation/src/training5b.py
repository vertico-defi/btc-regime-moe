"""Phase 5B fold-local training primitives; no evaluation labels accepted."""
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import models5b
PURGE=600200;STOP=1767225600000
BLOCKS=('A_fit','A_validation','B_fit','B_validation','C')
def _sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def _ms(y,m):return int(datetime(y,m,1,tzinfo=timezone.utc).timestamp()*1000)
def bounds(fold):
 if fold not in (1,2,3):raise ValueError('invalid fold')
 alo=_ms(2022,1);ahi=_ms(2021+fold,8);bhi=_ms(2021+fold,11);end=_ms(2022+fold,1);acut=alo+(ahi-alo)*85//100;bcut=ahi+(bhi-ahi)*85//100
 return {'A_fit':(alo,acut),'A_validation':(acut,ahi),'B_fit':(ahi,bcut),'B_validation':(bcut,bhi),'C':(bhi,end)}
def load_training(root,fold,guard):
 """Load only authenticated pre-E signals and purged A/B/C labels."""
 root=Path(root).resolve(strict=True)
 if not callable(guard) or not guard():raise RuntimeError('physical resource guard required')
 p=root/'labels'/f'fold{fold}.npz';receipt=json.loads((root/'receipts'/f'training_labels_fold{fold}.json').read_text())
 if receipt.get('status')!='pass_pre_evaluation_label_join' or receipt.get('fold')!=fold or receipt.get('E_outcomes_accessed') is not False or _sha(p)!=receipt['output_sha256']:raise ValueError('unverified training labels')
 with np.load(p,allow_pickle=False) as z:t=z['timestamp'];observed=z['observed'];outcome=z['outcome'];stored={n:z[n].copy() for n in BLOCKS}
 end=_ms(2022+fold,1)
 if t.dtype!=np.int64 or t.ndim!=1 or np.any(np.diff(t)<=0) or np.any(t>=end) or end>STOP or observed.shape!=t.shape or outcome.shape!=t.shape:raise ValueError('invalid pre-evaluation labels')
 features=[];times=[];inputs=[]
 for y in range(2022,2022+fold):
  for month in range(1,13):
   if not guard():raise RuntimeError('lost resource guard')
   key=f'{y:04d}-{month:02d}';path=root/'features'/f'{key}.npz';rec=json.loads((root/'receipts/features'/f'{key}.json').read_text())
   if rec.get('status')!='verified' or _sha(path)!=rec['output_sha256']:raise ValueError('signal source mismatch '+key)
   with np.load(path,allow_pickle=False) as z:ts=z['timestamp'];s=z[f'signal_fold{fold}']
   mlo=_ms(y,month);mhi=_ms(y+(month==12),month%12+1)
   if ts.dtype!=np.int64 or ts.ndim!=1 or s.shape!=(len(ts),6) or not np.isfinite(s).all() or np.any((ts<mlo)|(ts>=mhi)|(ts>=end)) or np.any(np.diff(ts)<=0):raise ValueError('invalid signal clock')
   times.append(ts);features.append(s);inputs.append(rec['output_sha256'])
 all_t=np.concatenate(times);all_S=np.concatenate(features)
 if np.any(np.diff(all_t)<=0):raise ValueError('training signal clock not unique and increasing')
 pos=np.searchsorted(all_t,t)
 if np.any(pos>=len(all_t)) or not np.array_equal(all_t[pos],t):raise ValueError('signal/label timestamp mismatch')
 S=all_S[pos];out={}
 for name,(lo,hi) in bounds(fold).items():
  mask=(t>=lo)&(t+PURGE<hi)
  if not np.array_equal(mask,stored[name]):raise ValueError('purged split mismatch '+name)
  use=mask&observed&np.isin(outcome,(1,2));y=(outcome[use]==1).astype(np.float64)
  clock=(all_t>=lo)&(all_t<hi)
  out[name]={'t':t[use],'S':S[use],'y':y,'all_t':t[mask],'all_S':S[mask],'clock_t':all_t[clock],'clock_S':all_S[clock]}
  if not len(y) or len(np.unique(y))<2:raise ValueError('training split lacks observed classes '+name)
 binding={'fold':fold,'label_sha256':receipt['output_sha256'],'signal_month_sha256':inputs,'cutoff_ms':end,'E_outcomes_accessed':False}
 return out,binding
def _loss(p,y):
 if not len(y):return None
 p=np.clip(np.asarray(p,dtype=np.float64),1e-12,1-1e-12);return float(np.mean(-y*np.log(p)-(1-y)*np.log1p(-p)))
def fit_expert(A,V,j):
 if j not in range(6):raise ValueError('expert index')
 fit=models5b.fit_head(A['S'][:,j],A['y']);scale=fit['scale'];gain=fit['gain'];pA=1/(1+np.exp(-np.clip(A['S'][:,j]/scale,-3,3)*gain));activeA=A['S'][:,j]!=0;entry={**fit,'expert':j+1,'training_hits':len(A['y']),'training_active':int(activeA.sum()),'training_active_upper':int(A['y'][activeA].sum()),'training_active_lower':int(activeA.sum()-A['y'][activeA].sum()),'training_loss_all_hits':_loss(pA,A['y']),'training_loss_active':_loss(pA[activeA],A['y'][activeA])}
 p=1/(1+np.exp(-np.clip(V['S'][:,j]/scale,-3,3)*gain));active=V['S'][:,j]!=0;entry.update(validation_hits=len(V['y']),validation_active=int(active.sum()),validation_loss_all_hits=_loss(p,V['y']),validation_loss_active=_loss(p[active],V['y'][active]));return entry
def fit_experts(data):
 if set(data)!=set(BLOCKS):raise ValueError('training block registry')
 return [fit_expert(data['A_fit'],data['A_validation'],j) for j in range(6)]
def fit_allocators(data,heads):
 if len(heads)!=6 or [x['expert'] for x in heads]!=list(range(1,7)):raise ValueError('expert registry')
 scales=np.array([x['scale'] for x in heads]);gains=np.array([x['gain'] for x in heads]);B=data['B_fit'];F=models5b.forecasts(B['S'],scales,gains);results={}
 for width in (4,6):
  q=models5b.fit_constant(F[:,:width],B['y']);results['K'+str(width)]={**q,'weights':q['weights'].tolist()}
 losses=[_loss(F[:,j],B['y']) for j in range(6)];chosen=int(np.argmin(np.asarray(losses)))+1
 return {'allocators':results,'single_expert':chosen,'B_fit_expert_losses':losses,'single_tie_rule':'lowest expert ID','B_fit_hits':len(B['y'])}
def fit_calibrations(data,heads,allocators,calibrate):
 if not callable(calibrate):raise TypeError('authenticated calibrator required')
 scales=np.array([x['scale'] for x in heads]);gains=np.array([x['gain'] for x in heads]);C=data['C'];F=models5b.forecasts(C['S'],scales,gains);P=models5b.policies(C['S'],F,np.asarray(allocators['allocators']['K4']['weights']),np.asarray(allocators['allocators']['K6']['weights']));out={}
 for j,name in enumerate(models5b.POLICIES[:12]):
  v=calibrate(P[:,j],C['y'],intercept=False,penalty=1e-4)
  if not isinstance(v,dict) or not np.isfinite(v.get('slope',np.nan)) or v['slope']<=0 or v.get('intercept')!=0.:raise ValueError('invalid calibration '+name)
  out[name]={'slope':float(v['slope']),'intercept':0.,'fallback':v.get('fallback'),'scope':'scoring_only','C_hits':len(C['y'])}
 return out
