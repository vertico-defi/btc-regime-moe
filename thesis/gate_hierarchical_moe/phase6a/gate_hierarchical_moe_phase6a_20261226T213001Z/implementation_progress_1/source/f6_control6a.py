"""Reconstruct inherited F6 forecasts and check saved account positive control."""
import hashlib,json,os
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];B=ROOT.parent/'gate_hierarchical_moe_phase5b_20261226T110718Z';CUTOFF=1767225600000

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def committed(folder,kind,key):
 rec=json.loads((folder/'COMMIT.json').read_text());binding=folder/'binding.json';arrays=folder/'arrays.npz'
 if rec.get('schema')!='phase5b-immutable-arrays-v1' or rec.get('kind')!=kind or rec.get('key')!=key or rec.get('binding_sha256')!=sha(binding) or rec.get('arrays_sha256')!=sha(arrays):raise ValueError('commit mismatch '+key)
 return json.loads(binding.read_text()),arrays
if json.loads((ROOT/'receipts/ORIGINAL_SCALES.json').read_text())['status']!='pass_original_signal_scales':raise ValueError('original scale audit required')
science=json.loads((B/'SCIENCE_COMPLETE.json').read_text());canon=B/'numeric/canonical.npz'
if sha(canon)!=science['files']['numeric/canonical.npz']:raise ValueError('canonical parent hash')
with np.load(canon,allow_pickle=False) as z:daily=z['daily'];extrema=z['extrema'];policies=z['policies']
if daily.shape!=(1096,3,14) or extrema.shape!=(3,3,14,5) or str(policies[8])!='F6':raise ValueError('canonical axes')
bands=(slice(0,365),slice(365,731),slice(731,1096));records=[]
for fold in (1,2,3):
 year=2022+fold;times=[];signal=[];digests=[]
 for month in range(1,13):
  key=f'{year:04d}-{month:02d}';p=B/'features'/f'{key}.npz';rec=json.loads((B/'receipts/features'/f'{key}.json').read_text())
  if rec['status']!='verified' or sha(p)!=rec['output_sha256']:raise ValueError('signal source '+key)
  with np.load(p,allow_pickle=False) as z:times.append(z['timestamp']);signal.append(z[f'signal_fold{fold}'])
  digests.append(rec['output_sha256'])
 t=np.concatenate(times);S=np.concatenate(signal)
 if np.any(t>=CUTOFF) or np.any(np.diff(t)<=0) or S.shape!=(len(t),6):raise ValueError('clock')
 heads=[json.loads((B/'models'/f'fold{fold}'/f'E{j}'/'payload.json').read_text()) for j in range(1,7)];scale=np.array([v['scale'] for v in heads]);gain=np.array([v['gain'] for v in heads]);F=1/(1+np.exp(-np.clip(S/scale,-3,3)*gain));F6=np.mean(F,axis=1)
 for eindex,seed in enumerate((42,43,44)):
  key=f'fold{fold}_e{seed}';binding,path=committed(B/'forecasts'/key,'evaluation_forecast',key)
  if binding.get('E_outcomes_accessed') is not False or binding['evaluation_signal_inputs']['monthly_signal_sha256']!=digests:raise ValueError('forecast dependency '+key)
  with np.load(path,allow_pickle=False) as z:
   if not np.array_equal(t,z['timestamp']) or not np.array_equal(S,z['signals']) or not np.array_equal(F,z['experts']) or not np.array_equal(F6,z['policies'][:,8]):raise ValueError('exact F6 reconstruction '+key)
   b=z['breakout'];p=z['policies'][:,8]
  account_key=key+'_F6_p20';_,ap=committed(B/'accounts'/account_key,'annual_account',account_key)
  with np.load(ap,allow_pickle=False) as z:
   d=z['daily'];ext=z['extrema'];scheduled=z['scheduled'];calls=z['calls'];exp=np.where(scheduled&(b>=.2),np.where(p>=.55,1,np.where(p<=.45,-1,0)),0)
   if not np.array_equal(exp,calls) or not np.array_equal(d,daily[bands[fold-1],eindex,8]) or not np.array_equal(ext,extrema[fold-1,eindex,8]) or abs(np.prod(1+d)-ext[2])>2e-10:raise ValueError('account control mismatch '+account_key)
  records.append({'key':account_key,'forecast_sha256':sha(path),'account_sha256':sha(ap),'forecast_rows':len(t),'raw_calls':int(np.count_nonzero(calls))})
 print(json.dumps({'stage':'F6_positive_control','fold':fold,'accounts_verified':3}),flush=True)
d=daily[:,:,8];x=extrema[:,:,8,:];cap=np.ones(3);peak=np.ones(3);dd=np.zeros(3);turn=np.zeros(3)
for row in x:
 lo,hi,end,inner,tr=row.T;dd=np.maximum.reduce((dd,inner,1-cap*lo/peak));peak=np.maximum(peak,cap*hi);cap*=end;turn+=tr
metric=[float(np.mean(np.prod(1+d,axis=0)-1)),float(np.mean(np.sqrt(365)*np.mean(d,axis=0)/np.std(d,axis=0,ddof=1))),float(np.mean(dd)),float(np.mean(turn))]
expect=[.12909232526416448,.5825443847846135,.11840235096365763,2049.3333333333335]
if not np.allclose(metric,expect,rtol=0,atol=1e-10):raise ValueError('F6 positive control aggregate '+str(metric))
result={'status':'pass_parent_F6_reconstruction_and_account_positive_control','accounts':records,'linked_mean':metric,'tolerance':1e-10,'remaining':'Verify 4B breakout streams independently and perform full independent account state and market-grid checks.'};path=ROOT/'receipts/F6_PARENT_CONTROL.json';fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(result),flush=True)
