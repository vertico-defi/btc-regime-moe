"""Full common-clock/context parity against frozen Phase 3A E streams."""
import json,os
import numpy as np
from inputs4a import ROOT,EX
from feature_stage4a import sha,atomic

def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('baseline verification requires guard')
 a=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z';cfg=a/'CONFIG_FROZEN.json'
 if sha(cfg)!='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8':raise ValueError('baseline config identity')
 hashes=json.loads(cfg.read_text())['artifact_sha256'];records=[]
 for fold in (1,2,3):
  months=[f'{2022+fold}-{m:02}' for m in range(1,13)];ts=[];contexts=[]
  for month in months:
   p=ROOT/'features'/f'{month}.npz';r=json.loads((ROOT/'features'/f'{month}.json').read_text())
   if sha(p)!=r['sha256']:raise ValueError('feature artifact mismatch')
   with np.load(p,allow_pickle=False) as z:ts.append(z['selected_timestamp']);contexts.append(z[f'h_fold{fold}'])
  t=np.concatenate(ts);h=np.concatenate(contexts)
  for seed in (42,43,44):
   name=f'data/fold{fold}_seed{seed}_E.npz';p=a/name
   if sha(p)!=hashes[name]:raise ValueError('baseline stream changed')
   with np.load(p,allow_pickle=False) as z:
    if not np.array_equal(t,z['timestamp']) or not np.array_equal(h,z['h']):raise ValueError('common support or original context differs from Phase 3A')
   records.append({'fold':fold,'seed':seed,'rows':len(t),'clock_exact':True,'context_exact':True})
   print(json.dumps({'phase':'baseline_full_context','verified_cells':len(records),'fold':fold,'seed':seed}),flush=True)
 result={'status':'pass','scope':'full E clock and five-column original gate context; not new fitted forecasts','records':records}
 atomic('full_baseline_context.json',result);return result
