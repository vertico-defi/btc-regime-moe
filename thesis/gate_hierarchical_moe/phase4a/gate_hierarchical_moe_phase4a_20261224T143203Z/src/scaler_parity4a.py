"""Audit the Phase 3A original-feature scaler on the common A-fit hit rows."""
import json,os
import numpy as np
from datetime import datetime
from inputs4a import ROOT,EX
from feature_stage4a import MONTHS,sha,atomic
from training_labels4a import training_labels,PURGE

def ms(v):return int(datetime.fromisoformat(v.replace('Z','+00:00')).timestamp()*1000)

def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('scaler audit requires guard')
 a=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z';cfg=a/'CONFIG_FROZEN.json';split=EX/'gate_hierarchical_moe/split_manifest.json'
 if sha(cfg)!='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8' or sha(split)!='cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f':raise ValueError('historical scaler dependencies')
 labels=ROOT/'supervised_support.json'
 if json.loads(labels.read_text())['status']!='pass':raise ValueError('supervised support prerequisite')
 hashes=json.loads(cfg.read_text())['artifact_sha256'];folds=json.loads(split.read_text())['folds'];results=[]
 for fold in (1,2,3):
  part=folds[fold-1];lo,hi=map(ms,part['A']);cut=lo+(hi-lo)*85//100;e_start=ms(part['E'][0]);ts=[];xs=[]
  for month in MONTHS:
   if int(month[:4])>=2022+fold:break
   p=ROOT/'features'/f'{month}.npz';r=json.loads((ROOT/'features'/f'{month}.json').read_text())
   if sha(p)!=r['sha256']:raise ValueError('feature artifact mismatch')
   with np.load(p,allow_pickle=False) as z:
    t=z['selected_timestamp'];m=(t>=lo)&(t+PURGE<cut)
    if m.any():ts.append(t[m]);xs.append(z[f'X_fold{fold}'][m])
  t=np.concatenate(ts);x=np.concatenate(xs);lab=training_labels(t,lo,cut,e_start);i=np.searchsorted(t,lab['timestamp'])
  if np.any(i>=len(t)) or not np.array_equal(t[i],lab['timestamp']):raise ValueError('A-fit label join')
  hit=lab['observed']&np.isin(lab['outcome'],[1,2]);x=x[i[hit]]
  sc_path=a/f'models/fold{fold}_scaler.json';key=f'models/fold{fold}_scaler.json'
  if sha(sc_path)!=hashes[key]:raise ValueError('historical scaler identity')
  sc=json.loads(sc_path.read_text());mean=x.mean(axis=0);sd=x.std(axis=0,ddof=0);const=sd==0;sd[const]=1
  if len(x)!=sc['A_fit_hits'] or not np.allclose(mean,sc['mean'],rtol=0,atol=1e-12) or not np.allclose(sd,sc['scale'],rtol=0,atol=1e-12) or not np.array_equal(const,sc['constant']):raise ValueError('historical A-fit scaler mismatch')
  results.append({'fold':fold,'A_fit_hits':len(x),'max_mean_error':float(np.max(np.abs(mean-np.asarray(sc['mean'])))),'max_scale_error':float(np.max(np.abs(sd-np.asarray(sc['scale'])))),'constant_columns_match':True})
  print(json.dumps({'phase':'historical_scaler_parity','verified_folds':len(results),'fold':fold}),flush=True)
 atomic('historical_scaler_parity.json',{'status':'pass','scope':'comparison with existing Phase 3A scaler; no Phase 4A scaler committed','records':results});return results
