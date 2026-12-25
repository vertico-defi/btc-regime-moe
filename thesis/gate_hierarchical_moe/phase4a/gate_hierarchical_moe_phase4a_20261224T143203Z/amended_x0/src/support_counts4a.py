"""Verify historical supervised support without decoding evaluation outcomes."""
import hashlib,json,os
from pathlib import Path
from datetime import datetime
import numpy as np
from inputs4a import ROOT,EX
from feature_stage4a import MONTHS,sha,atomic
from training_labels4a import Prefix,training_labels,BASE,STOP,STEP,PURGE

EXPECTED=[[35907,6731,8467,567,4893],[68611,3837,2213,1286,2321],[83509,14312,8729,504,7237]]
def ms(v):return int(datetime.fromisoformat(v.replace('Z','+00:00')).timestamp()*1000)

def authenticate_labels():
 p=EX/'gate_hierarchical_moe/data/phase0_corrected.csv';before=p.stat()
 with p.open('rb',buffering=0) as f:
  bounded=Prefix(f,(STOP-BASE)//STEP+1);buf=bytearray(262144)
  while bounded.readinto(buf):pass
 if bounded.left!=0 or bounded.digest.hexdigest()!='8e98702db26f364985e5d0ac5999c1dd8ee40a229e95f95a7df61834184670d4':raise ValueError('bounded label prefix hash mismatch')
 after=p.stat()
 if (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns):raise ValueError('label source changed')
 return {'sha256':bounded.digest.hexdigest(),'bytes':bounded.size,'exclusive_stop_ms':STOP,'source_identity':[after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns]}

def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('support verification requires guard')
 src=authenticate_labels();chunks=[]
 for month in MONTHS:
  p=ROOT/'features'/f'{month}.npz';r=json.loads((ROOT/'features'/f'{month}.json').read_text())
  if sha(p)!=r['sha256']:raise ValueError('feature data mismatch '+month)
  with np.load(p,allow_pickle=False) as z:chunks.append(z['selected_timestamp'])
 ts=np.concatenate(chunks)
 if len(ts)!=2040251 or np.any(np.diff(ts)<=0) or ts[-1]>=STOP:raise ValueError('common clock mismatch')
 split=EX/'gate_hierarchical_moe/split_manifest.json'
 if sha(split)!='cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f':raise ValueError('split mismatch')
 folds=json.loads(split.read_text())['folds'];records=[]
 for j,fold in enumerate(folds):
  starts={k:tuple(map(ms,fold[k])) for k in ('A','B','C','E')};e_start=starts['E'][0]
  lab=training_labels(ts,starts['A'][0],e_start,e_start);t=lab['timestamp'];obs=lab['observed'];y=lab['outcome'];parts=[]
  for name in ('A','B'):
   lo,hi=starts[name];cut=lo+(hi-lo)*85//100;parts.extend([(name+'_fit',lo,cut),(name+'_validation',cut,hi)])
  parts.append(('C',*starts['C']));row={'fold':j+1,'common_training_support':{},'prefix_bytes':lab['prefix_bytes'],'prefix_sha256':lab['prefix_sha256']};hit_counts=[]
  for name,lo,hi in parts:
   purged=(t>=lo)&(t+PURGE<hi);hit=purged&obs&np.isin(y,[1,2]);upper=int(np.count_nonzero(hit&(y==1)));lower=int(np.count_nonzero(hit&(y==2)));hit_counts.append(upper+lower)
   row['common_training_support'][name]={'purged_eligible':int(purged.sum()),'hits':upper+lower,'upper':upper,'lower':lower}
   if upper==0 or lower==0:raise ValueError('missing supervised direction class '+name)
  if hit_counts!=EXPECTED[j]:raise ValueError('registered pre-overlap/common hit counts mismatch '+str((j+1,hit_counts)))
  records.append(row);print(json.dumps({'phase':'supervised_support','verified_folds':len(records),'fold':j+1,'hit_counts':hit_counts}),flush=True)
 atomic('supervised_support.json',{'status':'pass','E_outcome_columns_read':False,'label_source':src,'records':records});return records
