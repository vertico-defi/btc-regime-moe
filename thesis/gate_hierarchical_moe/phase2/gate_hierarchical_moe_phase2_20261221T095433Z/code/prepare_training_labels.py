"""Prepare only purged A/B/C scoring labels, never later-year E scoring labels."""
import hashlib,io,json,os
from pathlib import Path
import numpy as np,pandas as pd
from inputs_f_reference import Prefix
from verify_clocks import A,BASE,STEP,read_prefix
from clock import make_parts,supervised_mask
P=Path(__file__).resolve().parent.parent

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()

def main():
 feature=P/'data/development_features.npz';feature_check=json.loads((P/'review/feature_preparation.json').read_text());assert feature_check['status']=='pass' and sha(feature)==feature_check['sha256']
 splitp=A/'split_manifest.json';assert sha(splitp)=='cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f';split=json.loads(splitp.read_text());parts={f:make_parts(split['folds'][f-1]) for f in (1,2,3)}
 with np.load(feature,allow_pickle=False) as z:t=z['timestamp']
 assert t.dtype==np.int64 and np.all(np.diff(t)>0);needed=np.zeros(len(t),dtype=bool)
 for fold in parts:
  for part in ('A_fit','A_validation','B_fit','B_validation','C'):
   lo,hi=parts[fold][part];needed|=supervised_mask(t,lo,hi)
 selected=t[needed];assert len(selected) and selected[-1]<int(pd.Timestamp('2025-01-01',tz='UTC').timestamp()*1000)
 # The full permitted prefix is rehashed without accessing outcomes first.
 source=A/'data/phase0_corrected.csv';before=source.stat();read_prefix('phase0_corrected.csv',['eligible_at_t']);after=source.stat();assert (before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns)
 limit=int(pd.Timestamp('2025-01-01',tz='UTC').timestamp()*1000);rows=(limit-BASE)//STEP;observed=np.zeros(len(selected),dtype=bool);outcome=np.full(len(selected),-1,dtype=np.int8);seen=np.zeros(len(selected),dtype=bool)
 with source.open('rb',buffering=0) as f:
  bounded=Prefix(f,rows+1)
  with io.BufferedReader(bounded,buffer_size=262144) as stream:
   for frame in pd.read_csv(stream,usecols=['decision_utc_ms','label_observed','outcome'],chunksize=50000):
    ts=frame['decision_utc_ms'].to_numpy(dtype=np.int64);pos=np.searchsorted(selected,ts);safe=np.minimum(pos,len(selected)-1);keep=(pos<len(selected))&(selected[safe]==ts)
    if not keep.any():continue
    # Mask by causal eligibility and at least one fold-specific purge before accessing label columns.
    subset=frame.loc[keep];p=pos[keep];assert not seen[p].any();seen[p]=True;obs=subset['label_observed'].to_numpy();assert np.isin(obs,[0,1]).all();obs=obs.astype(bool);observed[p]=obs
    if obs.any():
     val=subset.loc[obs,'outcome'].to_numpy();assert np.isin(val,[0,1,2]).all();outcome[p[obs]]=val.astype(np.int8)
  assert bounded.left==0
 after2=source.stat();assert (before.st_ino,before.st_size,before.st_mtime_ns)==(after2.st_ino,after2.st_size,after2.st_mtime_ns);assert seen.all()
 counts=[]
 for fold in parts:
  for part in ('A_fit','A_validation','B_fit','B_validation','C'):
   lo,hi=parts[fold][part];mask=supervised_mask(selected,lo,hi);observed_part=mask&observed;hits=observed_part&(outcome!=0);counts.append({'fold':fold,'part':part,'start_ms':lo,'end_ms':hi,'eligible_purged':int(mask.sum()),'observed':int(observed_part.sum()),'hits':int(hits.sum()),'upper':int((hits&(outcome==1)).sum()),'lower':int((hits&(outcome==2)).sum())});assert mask.sum()>0 and hits.sum()>0 and (hits&(outcome==1)).any() and (hits&(outcome==2)).any(),(fold,part)
 target=P/'data/training_labels.npz';tmp=P/'data/training_labels.tmp.npz';np.savez(tmp,timestamp=selected,label_observed=observed,outcome=outcome);os.replace(tmp,target);summary={'status':'pass','sha256':sha(target),'rows':len(selected),'last_ms':int(selected[-1]),'exclusive_market_label_stop_ms':limit,'mask_before_label_access':True,'parts':counts};(P/'review/training_labels_preparation.json').write_text(json.dumps(summary,indent=2)+'\n');print('TRAINING_LABELS_PREPARED',len(selected),'parts',len(counts),flush=True)
if __name__=='__main__':main()
