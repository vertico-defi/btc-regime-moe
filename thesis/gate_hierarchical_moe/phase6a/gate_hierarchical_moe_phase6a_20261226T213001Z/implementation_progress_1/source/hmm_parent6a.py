"""Read and authenticate bounded historical predecessor posterior identities."""
import hashlib,json,os
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];P=ROOT.parent/'gate_hierarchical_moe_phase5a_20261225T152253Z';CUTOFF=1767225600000

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
if json.loads((ROOT/'receipts/PARENT_MANIFESTS.json').read_text())['status']!='pass_parent_archive_manifests_acceptance_and_frozen_source':raise ValueError('predecessor metadata prerequisite')
design='54c2b5da917c6bd0b1be1d1ae61b229ebadfe2c595d1b8b99248bf7ffc402cd9';clock=json.loads((P/'receipts/hmm_clock_join.json').read_text());source=P/'data/hmm_emissions.npz'
if clock.get('status')!='pass_clock_join' or clock.get('rows')!=2040251 or sha(source)!=clock.get('output_sha256'):raise ValueError('bounded emission clock provenance')
with np.load(source,allow_pickle=False) as z:
 t=z['timestamp']
 if t.shape!=(2040251,) or np.any(np.diff(t)<=0) or np.any(t>=CUTOFF):raise ValueError('unbounded historical emission clock')
records=[]
for fold in (1,2,3):
 folder=P/'hmm'/f'fold{fold}';selection=folder/'SELECTED.json';s=json.loads(selection.read_text());marker=json.loads((folder/'FILTERED.json').read_text());params=folder/'selected.npz';arr=folder/'filtered.npz';rows=(1010996,1517526,2040251)[fold-1];fit=(240738,673394,1098970)[fold-1]
 if s.get('status')!='selected' or s.get('fold')!=fold or s.get('design_sha256')!=design or s.get('source_sha256')!=clock['output_sha256'] or s.get('parameters_sha256')!=sha(params) or len(s.get('attempts',[]))!=3 or sorted(s.get('permutation',[]))!=list(range(6)):raise ValueError('HMM selected metadata '+str(fold))
 if marker.get('status')!='pass_causal_filter' or marker.get('design_sha256')!=design or marker.get('fold')!=fold or marker.get('model_sha256')!=sha(selection) or marker.get('arrays_sha256')!=sha(arr) or marker['filter']['rows']!=rows:raise ValueError('HMM filtered binding '+str(fold))
 with np.load(arr,allow_pickle=False) as z:
  ts=z['timestamp'];q=z['q']
  if ts.shape!=(rows,) or not np.array_equal(ts,t[:rows]) or np.any(ts>=CUTOFF) or q.shape!=(rows,6) or not np.isfinite(q).all() or np.any(q<0) or np.any(abs(q.sum(axis=1)-1)>1e-12):raise ValueError('HMM posterior or clock invalid '+str(fold))
  if int(np.count_nonzero(ts<s['A_fit_cut']))!=fit:raise ValueError('HMM A-fit count '+str(fold))
  records.append({'fold':fold,'rows':rows,'hmm_fit_rows':fit,'filtered_sha256':sha(arr),'selection_sha256':sha(selection),'parameters_sha256':sha(params),'max_sum_error':float(np.max(abs(q.sum(axis=1)-1))),'last_timestamp':int(ts[-1])})
result={'status':'pass_parent_hmm_clock_and_array_bindings','folds':records,'remaining':'Independently reconstruct selected state recursion, resets, emissions and segment boundary behavior; authenticate signal and label lineage.'};path=ROOT/'receipts/HMM_PARENT_BINDINGS.json';fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(result),flush=True)
