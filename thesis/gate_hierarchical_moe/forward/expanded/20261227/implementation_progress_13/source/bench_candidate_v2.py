"""Synthetic inference-only timing; never an enrollment or full-load test."""
import hashlib,json,os,sys,time
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));from thin_path import load_candidate

def main():
 m=load_candidate();expected={v['key'] for v in json.loads((ROOT/'MODEL_INVENTORY.json').read_text())['labels']};f={'log_v':-7.,'vol':.0009,'T':.2,'Z':.3,'J':.1,'R':0.,'I':0,'D':1};row={'timestamp_ms':60000,'original':f,'X0':np.array([.2,.3,.1,0.,0.,0.,0.,0.,1.]),'price_extra':np.zeros(8),'L1':np.zeros(8),'signals':np.zeros(6),'hmm_emission':[-7.,0.]};dur=[]
 for i in range(1020):
  row['timestamp_ms']=(i+1)*60000;t=time.perf_counter_ns();out=m.infer(row);elapsed=(time.perf_counter_ns()-t)/1e6
  if set(out['predictions'])!=expected:raise ValueError('candidate roster mismatch '+str((sorted(expected-set(out['predictions']))[:3],sorted(set(out['predictions'])-expected)[:3])))
  if i>=20:dur.append(elapsed)
 arr=np.asarray(dur);result={'status':'pass_synthetic_inference_timing_only','samples':len(arr),'candidate_labels':621,'p50_ms':float(np.quantile(arr,.5)),'p95_ms':float(np.quantile(arr,.95)),'p99_ms':float(np.quantile(arr,.99)),'maximum_ms':float(arr.max()),'at_or_above_100_ms':int(np.count_nonzero(arr>=100)),'adapter_sha256':hashlib.sha256((HERE/'thin_path.py').read_bytes()).hexdigest(),'limitations':['Inference-only synthetic benchmark; no account events, persistence, full inventory, dashboard, live feed or production deadline verification.']};p=ROOT/'receipts/PARTIAL_INFERENCE_TIMING_V2.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
