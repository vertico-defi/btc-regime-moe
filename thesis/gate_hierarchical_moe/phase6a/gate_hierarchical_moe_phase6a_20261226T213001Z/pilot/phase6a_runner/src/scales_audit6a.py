"""Recompute original A-fit signal scales from authenticated hit rows."""
import hashlib,json,os
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];B=ROOT.parent/'gate_hierarchical_moe_phase5b_20261226T110718Z'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
labels=json.loads((ROOT/'receipts/LABEL_SAMPLES.json').read_text());signals=json.loads((ROOT/'receipts/SIGNAL_BINDINGS_SAMPLED.json').read_text())
if labels['status']!='pass_pre_evaluation_labels_and_independent_hit_samples' or signals['status']!='pass_monthly_signal_bindings_and_samples':raise ValueError('input audit missing')
results=[]
for fold in (1,2,3):
 lp=B/'labels'/f'fold{fold}.npz'
 if sha(lp)!=labels['folds'][fold-1]['label_sha256']:raise ValueError('label source changed')
 with np.load(lp,allow_pickle=False) as z:t=z['timestamp'];observed=z['observed'];outcome=z['outcome'];mask=z['A_fit']&observed&np.isin(outcome,(1,2))
 wanted=t[mask];parts=[];month_digests=[]
 for year in range(2022,2022+fold):
  for month in range(1,13):
   key=f'{year:04d}-{month:02d}';path=B/'features'/f'{key}.npz';r=json.loads((B/'receipts/features'/f'{key}.json').read_text())
   if sha(path)!=r['output_sha256']:raise ValueError('signal commitment changed '+key)
   month_digests.append(r['output_sha256'])
   with np.load(path,allow_pickle=False) as z:ts=z['timestamp'];s=z[f'signal_fold{fold}'];idx=np.searchsorted(wanted,ts);safe=np.minimum(idx,len(wanted)-1);keep=(idx<len(wanted))&(wanted[safe]==ts);parts.append(s[keep].copy())
 s=np.concatenate(parts)
 if s.shape!=(len(wanted),6):raise ValueError('A-fit signal clock join')
 for expert in range(1,7):
  folder=B/'models'/f'fold{fold}'/f'E{expert}';binding=folder/'binding.json';payload=folder/'payload.json';marker=json.loads((folder/'COMMIT.json').read_text());key=f'fold{fold}_E{expert}'
  if marker.get('schema')!='phase5b-immutable-unit-v1' or marker.get('kind')!='expert' or marker.get('key')!=key or marker['binding_sha256']!=sha(binding) or marker['payload_sha256']!=sha(payload):raise ValueError('expert commitment '+key)
  b=json.loads(binding.read_text());v=json.loads(payload.read_text())
  if b['sources']['label_sha256']!=sha(lp) or b['sources']['signal_month_sha256']!=month_digests or b['sources']['E_outcomes_accessed'] is not False:raise ValueError('expert input lineage '+key)
  active=s[:,expert-1];active=active[active!=0];value=max(float(np.sqrt(np.mean(active*active))),1e-8) if len(active) else 1.
  if value!=v['scale'] or len(active)!=v['active']:raise ValueError('A-fit scale mismatch '+key)
  results.append({'fold':fold,'expert':expert,'active_hits':len(active),'scale':value,'parent_payload_sha256':sha(payload)})
 print(json.dumps({'stage':'original_scales','fold':fold,'experts_verified':6}),flush=True)
result={'status':'pass_original_signal_scales','records':results,'training':'A-fit observed hits only','new_models_fitted':0};path=ROOT/'receipts/ORIGINAL_SCALES.json';fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(result),flush=True)
