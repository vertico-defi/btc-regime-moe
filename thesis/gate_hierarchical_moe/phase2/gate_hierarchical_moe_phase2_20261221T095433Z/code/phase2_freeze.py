"""Preflight and late immutable Phase 2 execution freeze; no E outcomes."""
import datetime,hashlib,json,os,platform,subprocess,sys
from pathlib import Path
import numpy as np,pandas as pd,scipy,torch
import verify_inputs
from decision_stream import ARMS
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';F=ROOT/'experiments/gate_hierarchical_moe_phase1f_20261220T173246Z';E=ROOT/'experiments/gate_hierarchical_moe_phase1e_20261219T191902Z'
REQUIRED=('phase2_freeze.py','phase2_driver.py','phase2_run_paths.py','phase2_reader.py','phase2_paths.py','phase2_stream_loader.py','phase2_evaluate.py','phase2_report.py','phase2_package.py','phase2_publish.py','paired_phase2.py','match_phase2.py','forecast_scoring.py','evaluation_labels.py','replay_adapter.py','engine.py','simulator.py','verify.py')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def atomic(p,x):
 tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n');os.replace(tmp,p)
def freeze():
 target=P/'CONFIG_FROZEN.json'
 if target.exists():
  from phase2_run_paths import config
  return config()
 if sha(P/'PROTOCOL.md')!='5d621442cbc2684a337c857297e74aa5c990a50348996b2638fe2de54b044906':raise ValueError('protocol fingerprint')
 for ref,expected in verify_inputs.REFS.items():
  if sha(ref)!=expected:raise ValueError('source reference fingerprint: '+ref.name)
 if any(not (P/'code'/x).is_file() for x in REQUIRED) or not (P/'run_phase2_remaining.sh').is_file():raise FileNotFoundError('complete pipeline implementation or launcher missing')
 if list((P/'pilot').glob('day*')) or (P/'runs').exists():raise ValueError('cannot freeze after Phase 2 pilot or production has started')
 for name in ('input_verification','clock_verification','feature_preparation','training_labels_preparation','training_label_scan','forecast_preparation','gate_fitting','gate_verification','C_calibration_verification','E_stream_verification','adapter_reference','training_reconciliation','stream_identity_verification','stream_loader_verification','real_gate_recovery'):
  p=P/f'review/{name}.json';d=json.loads(p.read_text());assert d['status']=='pass',name
 train=json.loads((P/'review/training_reconciliation.json').read_text());assert train['calibration_keys']==81 and train['stream_keys']==9 and train['gate_keys']==36 and all(x['gains']['M']==0 and x['derivative_at_zero']>=0 and x['curvature_at_zero']>0 for x in train['folds'])
 env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',CUDA_VISIBLE_DEVICES='')
 with (P/'review/test.log').open('w') as f:
  result=subprocess.run([sys.executable,'-B','-m','unittest','discover','-s','code','-p','test_*.py','-v'],cwd=P,env=env,stdout=f,stderr=subprocess.STDOUT)
 if result.returncode:raise RuntimeError('preflight test suite failed: review/test.log')
 old=json.loads((P/'review/input_verification.json').read_text());rows=verify_inputs.grid();assert rows==old['grid_months'];atomic(P/'review/freeze_grid_recheck.json',{'status':'pass','months':len(rows),'first':rows[0]['month'],'last':rows[-1]['month'],'no_2026_bytes_read':True})
 artifacts={}
 def add(p):
  if not p.is_file():raise FileNotFoundError(p)
  artifacts[p.relative_to(P).as_posix()]=sha(p)
 for name in ('PROTOCOL.md','CONTINUATION.md','HEAD_FIT_CONFIG.json','FORECAST_CONFIG.json','GATE_FIT_CONFIG.json','C_CALIBRATION_CONFIG.json','E_STREAM_CONFIG.json'):
  add(P/name)
 for f in (1,2,3):
  for name in (f'heads/fold{f}.json',f'gates/fold{f}_K.json',f'data/fold{f}_forecasts.npz'):add(P/name)
  for s in (42,43,44):
   add(P/f'data/fold{f}_seed{s}_streams.npz')
   for arm in ('A','A0','N','N0'):
    add(P/f'gates/fold{f}_seed{s}_{arm}.json');add(P/f'checkpoints/fold{f}_seed{s}_{arm}.pt')
   for arm in ARMS:add(P/f'calibration/fold{f}_seed{s}_{arm}.json')
 for name in ('development_features.npz','training_labels.npz'):add(P/'data'/name)
 for name in ('input_verification','clock_verification','feature_preparation','training_labels_preparation','training_label_scan','forecast_preparation','gate_fitting','gate_verification','C_calibration_verification','E_stream_verification','adapter_reference','training_reconciliation','stream_identity_verification','stream_loader_verification','real_gate_recovery','freeze_grid_recheck'):
  add(P/f'review/{name}.json')
 heads=[json.loads((P/f'heads/fold{f}.json').read_text()) for f in (1,2,3)];assert all(x['gains']['M']['gain']==0 for x in heads)
 spec={'status':'frozen_complete','frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'disclosure':'Freeze occurred after the fitted M gain was known to be zero in all folds; no Phase 2 E performance had been inspected.','run_id':P.name,'protocol_sha256':sha(P/'PROTOCOL.md'),'continuation_sha256':sha(P/'CONTINUATION.md'),'expected_keys':[[f,s,a] for f in (1,2,3) for s in (42,43,44) for a in ARMS],'arms':list(ARMS),'seeds':[42,43,44],'source_references':{'phase1_manifest_sha256':'f332fe6bb95e30f32314eaf6e15e6790a3883d88ef8574e8710ac0c361b062bf','phase1_split_sha256':'cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f','phase1e_zip_sha256':'5823dfe117d9104404107bef63a4d8fc87638bcab838ac1f27700e2919a106df','phase1f_zip_sha256':'e0d751c822956757339ef8852282f0ca7daa625fc0edd1b544c938ddb2ff56ff'},'artifact_sha256':artifacts,'code_sha256':{x.name:sha(x) for x in sorted((P/'code').glob('*.py'))},'launcher_sha256':sha(P/'run_phase2_remaining.sh'),'UTC_exclusive_market_limit_ms':1767225600000,'feature_windows':'31 consecutive endpoints, past-only and current-time eligibility','splits':json.loads((P/'HEAD_FIT_CONFIG.json').read_text())['splits'],'head_gains_M':[x['gains']['M']['gain'] for x in heads],'parameters':{'scalar_head':1,'constant_gate':1,'affine_gate':6,'neural_gate':57,'direct_classifier':10},'training':json.loads((P/'GATE_FIT_CONFIG.json').read_text())['optimizer'],'policy':{'breakout':'saved C-calibrated probability and exact A prevalence cutoff','direction':'raw pooled probability','entry_rule':'B >= cutoff and p >= 0.55 long or p <= 0.45 short','calendar':'t + 600200 < year end','entry_delay_ms':100,'barrier_fraction':.005,'deadline_ms':600000,'exit_delay_ms':100,'fees':0,'positions':'synthetic short, flat, long; no reversal; one outstanding instruction or position'},'metrics':{'return':'product of daily simple-return factors minus one','sharpe':'sqrt(365) times mean daily simple return divided by sample standard deviation; constant undefined','drawdown':'positive peak-to-trough fine-grid equity; daily separately','turnover':'absolute position-state changes; two per round trip','trade_attribution':'additive log growth, never Sharpe contributions'},'inference':{'primary':'N-A linked annualised Sharpe mean over seeds','mechanism':['N-N0','A-A0','N0-A0','(N-A)-(N0-A0)'],'benchmarks':['N-K','N-F','N-T','N-M','N-U','K-F'],'resamples':5000,'batch':100,'generator':'numpy.default_rng(20261219), reset each width','widths_days':[7,3,14],'blocks':'non-wrapping UTC day blocks within each year, truncated to original lengths, paired across all arms and seeds','interval':'pointwise 2.5/97.5 percentiles; undefined constituents propagate'},'tolerances':{'decisions_timestamps_counts_groups':'exact','accounting_abs':2e-10,'joint_sum_abs':1e-12,'probability_float64_abs':2e-16},'environment':{'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'scipy':scipy.__version__,'torch':str(torch.__version__),'threads':1,'device':'cpu','bytecode':'disabled'}}
 atomic(target,spec);atomic(P/'ENVIRONMENT.json',{'environment':spec['environment'],'paths':'All scientific input paths are relative to the project root; local data and checkpoints are excluded from compact export.','code_manifest':'CONFIG_FROZEN.json'});return spec,sha(target)
