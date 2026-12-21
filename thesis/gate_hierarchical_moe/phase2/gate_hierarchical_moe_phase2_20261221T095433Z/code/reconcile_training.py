"""Read-only dependency reconciliation and interim A/B training audit."""
import collections,hashlib,json,math,os
from pathlib import Path
import numpy as np
from clock import make_parts,supervised_mask
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';F=ROOT/'experiments/gate_hierarchical_moe_phase1f_20261220T173246Z'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 assert sha(P/'PROTOCOL.md')=='5d621442cbc2684a337c857297e74aa5c990a50348996b2638fe2de54b044906';inp=json.loads((P/'review/input_verification.json').read_text());assert inp['status']=='pass' and len(inp['grid_months'])==49 and inp['grid_2026_bytes_read'] is False
 for n in ('clock_verification','feature_preparation','training_labels_preparation','training_label_scan','forecast_preparation','gate_fitting','gate_verification','C_calibration_verification','E_stream_verification','adapter_reference'):
  x=json.loads((P/f'review/{n}.json').read_text());assert x['status']=='pass',n
 hc=json.loads((P/'HEAD_FIT_CONFIG.json').read_text());gc=json.loads((P/'GATE_FIT_CONFIG.json').read_text());cc=json.loads((P/'C_CALIBRATION_CONFIG.json').read_text());ec=json.loads((P/'E_STREAM_CONFIG.json').read_text());fc=json.loads((P/'FORECAST_CONFIG.json').read_text())
 for name,h in hc['dependencies']['code_sha256'].items():assert sha(P/'code'/name)==h,name
 for d in (gc['code_sha256'],cc['code_sha256'],ec['code']):
  for name,h in d.items():assert sha(P/'code'/name)==h,name
 assert sha(P/'code/prepare_forecasts.py')==fc['code_sha256']
 data=P/'data/development_features.npz';labels=P/'data/training_labels.npz';assert sha(data)==hc['dependencies']['features_sha256'] and sha(labels)==hc['dependencies']['labels_sha256'] and sha(labels)==gc['labels_sha256']==cc['labels_sha256']
 assert sha(P/'HEAD_FIT_CONFIG.json')==fc['head_config_sha256'] and sha(P/'FORECAST_CONFIG.json')==gc['forecast_config_sha256']==ec['forecast_config_sha256'] and sha(P/'GATE_FIT_CONFIG.json')==cc['gate_config_sha256']==ec['gate_config_sha256'] and sha(data)==fc['features_sha256']
 E=ROOT/'experiments/gate_hierarchical_moe_phase1e_20261219T191902Z'
 for fold in (1,2,3):
  for seed in (42,43,44):
   assert sha(A/f'runs/phase1/fold{fold}_seed{seed}/transforms.json')==hc['dependencies']['transform_hashes'][f'fold{fold}_seed{seed}']
   assert sha(E/f'data/fold{fold}_seed{seed}_breakout.npz')==ec['breakout_files'][f'{fold}_{seed}']
   for arm in ('A','A0','N','N0'):assert sha(P/f'gates/fold{fold}_seed{seed}_{arm}.json')==ec['gate_files'][f'{fold}_{seed}_{arm}']
  assert sha(P/f'gates/fold{fold}_K.json')==ec['gate_files'][f'{fold}_K']
 streamrec=json.loads((P/'review/E_stream_verification.json').read_text());assert streamrec['config_sha256']==sha(P/'E_STREAM_CONFIG.json') and len(streamrec['records'])==9
 for x in streamrec['records']:assert sha(P/f'data/fold{x["fold"]}_seed{x["seed"]}_streams.npz')==x['stream_sha256']
 assert json.loads((P/'review/C_calibration_verification.json').read_text())['config_sha256']==sha(P/'C_CALIBRATION_CONFIG.json')
 for f in (1,2,3):
  assert sha(P/f'heads/fold{f}.json')==fc['heads_sha256'][str(f)]
  assert sha(P/f'data/fold{f}_forecasts.npz')==gc['forecast_files'][str(f)]==cc['forecast_hashes'][str(f)]
  for seed in (42,43,44):
   for arm in ('T','M','F','K','A','N','A0','N0','U'):
    x=json.loads((P/f'calibration/fold{f}_seed{seed}_{arm}.json').read_text());assert (x['fold'],x['seed'],x['arm'],x['fingerprint'])==(f,seed,arm,sha(P/'C_CALIBRATION_CONFIG.json')) and x['trading_uses_calibration'] is False
   for arm in ('A','A0','N','N0'):
    x=json.loads((P/f'gates/fold{f}_seed{seed}_{arm}.json').read_text());cp=P/f'checkpoints/fold{f}_seed{seed}_{arm}.pt';assert x['checkpoint_sha256']==sha(cp) and x['fingerprint']==f'{sha(P/"GATE_FIT_CONFIG.json")}:fold{f}:seed{seed}:arm{arm}'
  k=json.loads((P/f'gates/fold{f}_K.json').read_text());assert k['fingerprint']==sha(P/'GATE_FIT_CONFIG.json')
 with np.load(data,allow_pickle=False) as z:t=z['timestamp'];R=z['R'];I=z['I']
 with np.load(labels,allow_pickle=False) as z:ts=z['timestamp'];obs=z['label_observed'];y=z['outcome']
 pos=np.searchsorted(t,ts);assert np.all(pos<len(t)) and np.array_equal(t[pos],ts);split=json.loads((A/'split_manifest.json').read_text());table=[];gate=[]
 for f in (1,2,3):
  lo,hi=make_parts(split['folds'][f-1])['A_fit'];rows=np.flatnonzero(supervised_mask(ts,lo,hi));rows=rows[obs[rows]&np.isin(y[rows],[1,2])];x=R[pos[rows]];up=(y[rows]==1).astype(float);der=float(np.mean((.5-up)*x));curv=float(.25*np.mean(x*x)+1e-6);head=json.loads((P/f'heads/fold{f}.json').read_text());saved=head['gains']['M'];assert len(rows)==head['train_hits'] and int(up.sum())==head['train_upper'] and int(I[pos[rows]].sum())==head['active_training_hits'];assert math.isclose(der,saved['derivative_at_zero'],abs_tol=1e-14,rel_tol=1e-12) and curv>0
  if saved['gain']==0:assert der>=0
  table.append({'fold':f,'hits':len(rows),'upper':int(up.sum()),'lower':int(len(up)-up.sum()),'active':int(I[pos[rows]].sum()),'derivative_at_zero':der,'curvature_at_zero':curv,'gains':{k:v['gain'] for k,v in head['gains'].items()},'derivatives_at_zero':{k:v['derivative_at_zero'] for k,v in head['gains'].items()},'validation_logloss':head['validation_logloss']})
  for seed in (42,43,44):
   for arm in ('A','A0','N','N0'):
    d=json.loads((P/f'gates/fold{f}_seed{seed}_{arm}.json').read_text());gate.append({k:d[k] for k in ('fold','seed','arm','fit_hits','validation_hits','best_epoch','final_epoch','cap_hit')})
 assert len(gate)==36
 out={'status':'pass','label_columns_after_A_fit_mask':True,'independent_boundary_derivative_and_curvature':True,'folds':table,'gates':gate,'calibration_keys':81,'stream_keys':9,'gate_keys':36};(P/'review/training_reconciliation.json').write_text(json.dumps(out,indent=2)+'\n')
 lines=['# Interim training review — not an E performance result','','This is an interim review of frozen A/B/C preparation. No Phase 2 pilot or production performance has been inspected. The constrained M boundary was independently checked from purged A-fit labels and features: derivative at zero is nonnegative, and curvature is strictly positive because the fixed penalty is positive. The stored second-method field alone is not used as evidence.','','| Fold | A-fit hits | Upper | Lower | Active hits | M gain | M derivative at zero | Curvature at zero |','|---:|---:|---:|---:|---:|---:|---:|---:|']
 for x in table:lines.append(f"| {x['fold']} | {x['hits']} | {x['upper']} | {x['lower']} | {x['active']} | {x['gains']['M']:.9g} | {x['derivative_at_zero']:.9g} | {x['curvature_at_zero']:.9g} |")
 lines+=['','Each row below records the original scalar gains and derivatives at zero and the original A-validation losses. These are diagnostic results, not model-selection criteria.','','| Fold | Gains: T, M, −Z, active J | Derivatives at zero: T, M, −Z, active J | Validation log loss: T, M, −Z, active J, U |','|---:|---|---|---|']
 for x in table:
  keys=('T','M','old_negative_Z_probe','active_J_probe');fmt=lambda d,ks:', '.join(f'{d[k]:.8g}' for k in ks);lines.append(f"| {x['fold']} | {fmt(x['gains'],keys)} | {fmt(x['derivatives_at_zero'],keys)} | {fmt(x['validation_logloss'],keys+('U',))} |")
 lines+=['','| Fold | Seed | Arm | B-fit hits | B-validation hits | Best epoch | Final epoch | Cap hit |','|---:|---:|---|---:|---:|---:|---:|---|']
 for x in gate:lines.append(f"| {x['fold']} | {x['seed']} | {x['arm']} | {x['fit_hits']} | {x['validation_hits']} | {x['best_epoch']} | {x['final_epoch']} | {x['cap_hit']} |")
 lines+=['','A zero M gain is a valid boundary estimate: the expert is neutral, and the gate can attenuate trend confidence but cannot reverse its side. See [training reconciliation](training_reconciliation.json), [gate verification](gate_verification.json), [label scan](training_label_scan.json), [input verification](input_verification.json), and [stream verification](E_stream_verification.json).',''];(P/'review/TRAINING_REVIEW.md').write_text('\n'.join(lines));print('TRAINING_RECONCILED',len(table),len(gate),flush=True)
if __name__=='__main__':main()
