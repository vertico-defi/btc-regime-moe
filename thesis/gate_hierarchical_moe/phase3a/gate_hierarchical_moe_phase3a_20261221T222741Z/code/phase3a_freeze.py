"""Immutable experiment design and production input binding."""
import hashlib,json,os,platform,sys
from pathlib import Path
import numpy, scipy, torch
from routing import ARMS
P=Path(__file__).resolve().parent.parent
PROTOCOL='21ac1fd7d4839c5e91d5ae426b26b920417f7e4ac5b3b0ccde4a4853192c6b63'
FIT_CODE=('bank.py','allocators.py','compile_streams.py','clock.py','training_data.py','mixture.py','fit_core.py','constant_gate.py','routing.py','phase1_models_ref.py')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def atomic(path,obj):
 tmp=path.with_name(path.name+'.tmp');tmp.write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+'\n');os.replace(tmp,path)
def design():
 p=P/'DESIGN_FROZEN.json';assert sha(P/'PROTOCOL.md')==PROTOCOL
 if p.exists():
  from bank import design as verify
  return verify()
 if (P/'models').exists() and any((P/'models').rglob('COMMIT.json')):raise RuntimeError('model artifacts exist without design freeze')
 pre=json.loads((P/'review/preflight.json').read_text());assert pre['status']=='pass'
 required=('phase3a_driver.py','phase3a_run_paths.py','phase3a_pilot_checks.py','phase3a_evaluate.py','phase3a_report.py','phase3a_package.py','phase3a_publish.py')
 for name in (*FIT_CODE,*required):
  if not (P/'code'/name).is_file():raise RuntimeError('missing integrated implementation '+name)
 inventory={q.name:sha(q) for q in sorted((P/'code').glob('*.py'))}
 d={'status':'frozen_complete','protocol_sha256':PROTOCOL,'preflight_sha256':sha(P/'review/preflight.json'),'scientific_authority':'PROTOCOL.md sections 1–12; all details therein are binding','code_sha256':{k:inventory[k] for k in FIT_CODE},'source_inventory_sha256':inventory,'launcher_sha256':sha(P/'run_phase3a.sh'),
 'dependency_sha256':{'phase2_review_zip':'1307e14d7c547de47a3f93cfe73d5c083db078fb6951003e39e89e4eb89f4b48','phase2_config':'dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5','features':'a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff','labels':'4da678aa0bc328e841332ca6979ed0a106ef953bb51441e137d66c6e0f65fcd9','phase1_manifest':'f332fe6bb95e30f32314eaf6e15e6790a3883d88ef8574e8710ac0c361b062bf','split':'cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f'},
 'partitions':{'P':['2021-07-01','2022-01-01'],'A_start':'2022-01-01','A_end':'August 1 of evaluation year minus 1','B':['August 1 of evaluation year minus 1','November 1 of evaluation year minus 1'],'C':['November 1 of evaluation year minus 1','January 1 of evaluation year'],'E':['January 1 of evaluation year','January 1 of following year'],'A_B_fit_fraction_of_elapsed_time':0.85,'purge_ms':600200,'strict_purge':True,'market_stop_exclusive_ms':1767225600000},
 'features':['T','Z','J','R','context_log_v','context_abs_T','context_abs_Z','I','D'],'context':['context_log_v','context_abs_T','context_abs_Z','I','D'],'standardisation':'A-fit observed hits only; population scale, constants map to zero','supervision':'observed first hits only; upper=1, lower=0; observed neither excluded',
 'seeds':[42,43,44],'seed_map':'first 8 SHA256 bytes big endian of p3a|fold|seed|model|purpose|epoch modulo 2^63; AN shared gate order','folds':[1,2,3],
 'models':{'experts':'four independent 9-8-1 tanh MLPs, 89 parameters each','S':'9-40-1 tanh MLP, 441 parameters','K':'float64 simplex mean BCE minimisation','A':'linear 5-to-4 softmax, 24 parameters','N':'5-8-4 tanh softmax, 84 parameters; 440 including bank','F':'uniform mean','U':'frozen phase 2 logistic'},'arms':list(ARMS),'comparisons':['N-A','N-F','N-K','N-S','N-U','N-E1','N-E2','N-E3','N-E4','A-K','K-F'],
 'optimisation':{'dtype':'float64','device':'cpu','deterministic':True,'loss':'natural prevalence mean binary cross entropy','optimizer':'Adam','lr':0.001,'betas':[0.9,0.999],'eps':1e-8,'batch_size':512,'max_epochs':300,'patience':20,'min_improvement':1e-7,'validation':'strict first improvement; never refit on validation'},'execution':{'single_worker':True,'thread_count':1,'priority':'nice 19 idle I/O if available','direction':'raw','breakout':'shared calibrated phase 2','guard':'annual end; no quote from next year','replay':'phase3a_reader authenticated committed account'},'statistics':{'primary':'mean across seeds of linked N minus A gross Sharpe','sharpe':'sqrt(365)*mean daily simple return/sample std ddof 1','bootstrap':'paired non-wrapping moving blocks independently per year, same days across all accounts','widths_days':[7,3,14],'draws':5000,'batch':100,'seed':20261219,'percentiles':[2.5,97.5]},'tolerances':{'simplex_feasibility':1e-10,'simplex_baseline_objective':1e-9,'simplex_gap':1e-7},'expected':{'banks':9,'expert_fits':36,'single_fits':9,'gate_fits':18,'constant_solutions':9,'calibrations':90,'annual_accounts':90,'linked_accounts':30,'account_days':32880,'paired_intervals':33,'keys':[[f,s,a] for f in (1,2,3) for s in (42,43,44) for a in ARMS]},'versions':{'python':platform.python_version(),'numpy':numpy.__version__,'scipy':scipy.__version__,'torch':torch.__version__,'platform':platform.platform()}}
 atomic(p,d)
 from bank import design as verify
 return verify()
def config():
 from bank import design as check_design
 d,dh=check_design();pilot=json.loads((P/'review/pilot_check.json').read_text());assert pilot['status']=='pass' and pilot['design_sha256']==dh
 paths=[]
 for fold in (1,2,3):
  paths.append(f'models/fold{fold}_scaler.json')
  for seed in (42,43,44):
   base=f'fold{fold}_seed{seed}'
   for name in ('E1','E2','E3','E4','S'):
    paths.extend([f'models/{base}/{name}/COMMIT.json',f'models/{base}/{name}/selected.npz'])
   for name in ('A','N'):paths.extend([f'allocators/{base}/{name}/COMMIT.json',f'allocators/{base}/{name}/selected.npz'])
   paths.append(f'allocators/{base}/K.json')
   for name in ('bank','routed','E'):paths.extend([f'data/{base}_{name}.npz',f'data/{base}_{name}_COMMIT.json'])
   paths.extend(f'calibration/{base}_{a}.json' for a in ARMS)
 artifacts={x:sha(P/x) for x in paths}
 obj={'status':'frozen_complete','design_sha256':dh,'pilot_sha256':sha(P/'review/pilot_check.json'),'expected_keys':d['expected']['keys'],'artifact_sha256':artifacts}
 p=P/'CONFIG_FROZEN.json'
 if p.exists():
  if json.loads(p.read_text())!=obj:raise ValueError('frozen config or dependencies changed')
 else:atomic(p,obj)
 return obj,sha(p)
