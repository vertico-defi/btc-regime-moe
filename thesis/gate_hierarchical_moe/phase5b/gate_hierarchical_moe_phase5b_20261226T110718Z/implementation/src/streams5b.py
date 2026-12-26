"""Chronological shared six-head and policy forecast stream generation."""
import hashlib,json,datetime
from pathlib import Path
import numpy as np
import models5b
STOP=1767225600000

def training_forecasts(data,heads):
 if len(heads)!=6 or [v['expert'] for v in heads]!=list(range(1,7)):raise ValueError('expert identity')
 scales=np.array([v['scale'] for v in heads]);gains=np.array([v['gain'] for v in heads]);out={}
 for name in ('B_fit','B_validation','C'):
  block=data[name];t=np.asarray(block['clock_t']);S=np.asarray(block['clock_S'])
  if t.dtype!=np.int64 or t.ndim!=1 or S.shape!=(len(t),6) or np.any(np.diff(t)<=0) or not np.isfinite(S).all():raise ValueError('invalid training forecast clock')
  F=models5b.forecasts(S,scales,gains)
  out[name+'_t']=t;out[name+'_experts']=F
 return out

def select_hits(streams,name,t):
 clock=streams[name+'_t'];F=streams[name+'_experts'];t=np.asarray(t)
 if t.dtype!=np.int64 or t.ndim!=1 or np.any(np.diff(t)<=0):raise ValueError('invalid hit timestamp')
 pos=np.searchsorted(clock,t)
 if np.any(pos>=len(clock)) or not np.array_equal(clock[pos],t):raise ValueError('hit outside sealed forecast clock')
 return F[pos]

def _sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def evaluation_signals(root,fold,guard):
 root=Path(root).resolve(strict=True)
 if fold not in (1,2,3) or not callable(guard) or not guard():raise ValueError('fold/guard')
 year=2022+fold;times=[];values=[];binding=[]
 for month in range(1,13):
  if not guard():raise RuntimeError('lost resource guard')
  name=f'{year:04d}-{month:02d}';path=root/'features'/f'{name}.npz';rec=json.loads((root/'receipts/features'/f'{name}.json').read_text())
  if rec.get('status')!='verified' or _sha(path)!=rec['output_sha256']:raise ValueError('signal source mismatch '+name)
  with np.load(path,allow_pickle=False) as z:t=z['timestamp'];s=z[f'signal_fold{fold}']
  start=int(datetime.datetime(year,month,1,tzinfo=datetime.timezone.utc).timestamp()*1000)
  end=int(datetime.datetime(year+(month==12),month%12+1,1,tzinfo=datetime.timezone.utc).timestamp()*1000)
  if t.dtype!=np.int64 or t.ndim!=1 or s.shape!=(len(t),6) or not np.isfinite(s).all() or np.any((t<start)|(t>=end)|(t>=STOP)) or np.any(np.diff(t)<=0):raise ValueError('invalid evaluation signal input')
  times.append(t);values.append(s);binding.append(rec['output_sha256'])
 ts=np.concatenate(times);S=np.concatenate(values)
 if np.any(np.diff(ts)<=0) or not len(ts):raise ValueError('evaluation clock discontinuity')
 return ts,S,{'fold':fold,'year':year,'monthly_signal_sha256':binding,'E_outcomes_accessed':False}
def forecast(t,S,heads,allocation):
 t=np.asarray(t);S=np.asarray(S,dtype=np.float64)
 if t.dtype!=np.int64 or t.ndim!=1 or S.shape!=(len(t),6) or (len(t)>1 and np.any(np.diff(t)<=0)) or np.any(t>=STOP) or not np.isfinite(S).all():raise ValueError('invalid stream inputs')
 if len(heads)!=6 or [x['expert'] for x in heads]!=list(range(1,7)) or allocation['single_expert'] not in range(1,7):raise ValueError('unverified model identity')
 scales=np.array([v['scale'] for v in heads]);gains=np.array([v['gain'] for v in heads]);F=models5b.forecasts(S,scales,gains);w4=np.asarray(allocation['allocators']['K4']['weights']);w6=np.asarray(allocation['allocators']['K6']['weights']);P=models5b.policies(S,F,w4,w6)
 if P.shape!=(len(t),12) or not np.isfinite(P).all() or np.any((P<0)|(P>1)):raise ValueError('invalid policy forecasts')
 return {'timestamp':t,'signals':S,'experts':F,'policies':P,'selected':P[:,allocation['single_expert']-1]}

def evaluation_forecast(t,S,parent_t,parent_b,heads,allocation):
 """Form the complete E-clock stream before any pilot or replay slicing."""
 out=forecast(t,S,heads,allocation);parent_t=np.asarray(parent_t);b=np.asarray(parent_b)
 if parent_t.dtype!=np.int64 or not np.array_equal(parent_t,t) or b.dtype!=np.float64 or b.shape!=t.shape or not np.isfinite(b).all() or np.any((b<0)|(b>1)):raise ValueError('inherited breakout clock/probability mismatch')
 P=out['policies'];joint=np.stack((b[:,None]*P,b[:,None]*(1-P),np.broadcast_to((1-b)[:,None],P.shape)),axis=-1)
 if not np.all(np.abs(joint.sum(axis=-1)-1)<=1e-12) or np.any((joint<0)|(joint>1)):raise ValueError('invalid joint probability mass')
 out['breakout']=b
 return out
