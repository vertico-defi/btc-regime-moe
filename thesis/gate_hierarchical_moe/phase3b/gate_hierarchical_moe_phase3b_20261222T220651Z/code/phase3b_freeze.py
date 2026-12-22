"""Phase 3B immutable design and production dependency inventories."""
import hashlib,json,os,platform
from pathlib import Path
import numpy,scipy,torch
from phase3b_registry import ARMS,TASKS,FOLDS,SEEDS,PARAMETERS,CONTRASTS,REGISTRY_VERSION
from fit_core import sha
P=Path(__file__).resolve().parent.parent
PROTOCOL='d6452c594ad3a87d1c09cb17ac72432fb67bb08f307467c19362055ab3ce2534'
def atomic(p,x):
 tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(x,indent=2,sort_keys=True,allow_nan=False)+'\n');os.replace(tmp,p)
def design():
 p=P/'DESIGN_FROZEN.json'
 if sha(P/'PROTOCOL.md')!=PROTOCOL:raise ValueError('protocol identity mismatch')
 if p.exists():
  from phase3b_training import frozen_design
  return frozen_design()
 if (P/'fits').exists() and any((P/'fits').rglob('COMMIT.json')):raise ValueError('real fit artifacts without frozen design')
 receipts={}
 for name in ('preflight.json','phase3a_authentication.json','label_audit.json','start_predictions.json','integration_tests.json','integration_fixture.json'):
  q=P/'review'/name
  if not q.is_file():raise RuntimeError('missing prerequisite '+name)
  d=json.loads(q.read_text())
  if d.get('status')!='pass':raise ValueError('failed prerequisite '+name)
  receipts[name]=sha(q)
 fixture=json.loads((P/'review/integration_fixture.json').read_text());tests=json.loads((P/'review/integration_tests.json').read_text());inventory={q.name:sha(q) for q in sorted((P/'code').glob('*.py'))}
 for label,r in (('fixture',fixture),('tests',tests)):
  if r.get('code_sha256')!=inventory or r.get('launcher_sha256')!=sha(P/'run_phase3b.sh'):raise ValueError(label+' evidence stale or incomplete')
 publisher={q.name:sha(q) for q in sorted((P/'publication_fixture').glob('*.py'))}
 if fixture.get('publisher_fixture_sha256')!=publisher or not publisher:raise ValueError('publication fixture evidence stale or incomplete')
 if fixture.get('scope')!='complete_same_driver_end_to_end' or fixture.get('production_markers_created') is not False:raise ValueError('fixture scope incomplete')
 d={'status':'frozen_complete','protocol_sha256':PROTOCOL,'scientific_authority':'PROTOCOL.md sections 1--13; full protocol remains binding','preflight_sha256':receipts['preflight.json'],'prerequisite_sha256':receipts,'complete_driver_fixture_sha256':receipts['integration_fixture.json'],'code_sha256':inventory,'launcher_sha256':sha(P/'run_phase3b.sh'),
 'dependency_sha256':{'phase3a_archive':'054f84ff02bda6ecf940f793ae46f9e08f74fa67822bfda4687b6242672cba2c','phase3a_protocol':'21ac1fd7d4839c5e91d5ae426b26b920417f7e4ac5b3b0ccde4a4853192c6b63','phase3a_design':'00149c3db5fbbddd4aca0fa54b24ff975a4e561eb5dc74ebb5d0b92c969698a9','phase3a_config':'c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8','phase3a_evaluation':'0243fc36692509b84c780af7fadffba80a4b0c366bd5df7632aca4076a2da05a','phase2_config':'dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5','features':'a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff','labels':'4da678aa0bc328e841332ca6979ed0a106ef953bb51441e137d66c6e0f65fcd9','phase1_manifest':'f332fe6bb95e30f32314eaf6e15e6790a3883d88ef8574e8710ac0c361b062bf','split':'cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f'},
 'partitions':{'P':['2021-07-01','2022-01-01'],'A_start':'2022-01-01','A_end':'August 1 of evaluation year minus 1','B':['August 1 of evaluation year minus 1','November 1 of evaluation year minus 1'],'C':['November 1 of evaluation year minus 1','January 1 of evaluation year'],'E':['January 1 of evaluation year','January 1 of following year'],'A_B_fit_fraction_of_elapsed_time':0.85,'purge_ms':600200,'strict_purge':True,'market_stop_exclusive_ms':1767225600000},
 'features':['T','Z','J','R','context_log_v','context_abs_T','context_abs_Z','I','D'],'context':['context_log_v','context_abs_T','context_abs_Z','I','D'],'standardisation':'reuse authenticated Phase 3A A-fit-hit scaler; zero constant columns','supervision':'observed first hits only; upper=1 lower=0; observed neither excluded',
 'folds':list(FOLDS),'seeds':list(SEEDS),'seed_map':'first 8 SHA256 bytes big endian of p3a|fold|seed|model|purpose|epoch modulo 2^63; AN shared permutation for all six Phase 3B tasks',
 'models':{'experts':'four independently cloned 9-8-1 tanh MLPs, 89 parameters each','Sf_Sj':'9-40-1 tanh MLP, 441 parameters','Af_Aj':'5-4 softmax, 24 parameters','Nf_Nj':'5-8-4 tanh softmax, 84 parameters','fixed_equal':'uniform four-way weights','U':'frozen Phase 2 logistic'},'registry_version':REGISTRY_VERSION,'arms':list(ARMS),'tasks':list(TASKS),'trainable_parameters':PARAMETERS,'contrasts':CONTRASTS,
 'optimisation':{'dtype':'float64','device':'cpu','deterministic':True,'loss':'negative log of weighted mean conditional expert likelihood','joint_gradients':'live recomputed expert logits','optimizer':'Adam','lr':0.001,'betas':[0.9,0.999],'eps':1e-8,'batch_size':512,'max_epochs':300,'patience':20,'min_improvement':1e-7,'epoch_zero_selectable':True,'refit_validation':False},
 'execution':{'single_worker':True,'thread_count':1,'priority':'nice 19 idle I/O if available','direction':'raw','breakout':'shared calibrated phase 2','guard':'annual end; no quote from next year','groups':'strictly positive votes of original frozen bank'},'statistics':{'primary':'mean across seeds of linked Nj minus Aj gross Sharpe','interaction':'Nj minus Aj minus Nf plus Af on same paired draws','sharpe':'sqrt(365)*mean daily simple return/sample std ddof 1','bootstrap':'paired non-wrapping moving blocks independently per year, same days across all accounts','widths_days':[7,3,14],'draws':5000,'batch':100,'seed':20261219,'percentiles':[2.5,97.5]},
 'tolerances':{'probabilities_absolute':1e-12,'wealth_absolute':2e-10},'expected':{'starting_networks':45,'fit_tasks':54,'calibrations':81,'annual_accounts':81,'linked_accounts':27,'account_days':29592,'paired_intervals':39,'keys':[[f,s,a] for f in FOLDS for s in SEEDS for a in ARMS]},'versions':{'python':platform.python_version(),'numpy':numpy.__version__,'scipy':scipy.__version__,'torch':torch.__version__,'platform':platform.platform()}}
 atomic(p,d)
 from phase3b_training import frozen_design
 return frozen_design()

def config():
 from phase3b_training import frozen_design
 d,dh=frozen_design();pilot=json.loads((P/'review/pilot_check.json').read_text())
 if pilot.get('status')!='pass' or pilot.get('design_sha256')!=dh:raise ValueError('verified pilot required')
 paths=[]
 for fold in FOLDS:
  for seed in SEEDS:
   base=f'fold{fold}_seed{seed}';paths.append(f'fits/{base}/INITIALIZATION.json')
   for arm in TASKS:paths.extend([f'fits/{base}/{arm}/COMMIT.json',f'fits/{base}/{arm}/selected.npz'])
   for kind in ('inference','E'):paths.extend([f'data/{base}_{kind}.npz',f'data/{base}_{kind}_COMMIT.json'])
   paths.extend(f'calibration/{base}_{arm}.json' for arm in ARMS)
 expected={f'fits/fold{f}_seed{s}/{a}/COMMIT.json' for f in FOLDS for s in SEEDS for a in TASKS};actual={q.relative_to(P).as_posix() for q in P.glob('fits/fold*_seed*/*/COMMIT.json')}
 if actual!=expected:raise ValueError('fit exact key set mismatch')
 expected_cal={f'calibration/fold{f}_seed{s}_{a}.json' for f in FOLDS for s in SEEDS for a in ARMS};actual_cal={q.relative_to(P).as_posix() for q in P.glob('calibration/fold*_seed*_*.json')}
 if expected_cal!=actual_cal:raise ValueError('calibration exact key set mismatch')
 if (P/'review/code_repair.json').exists():paths.extend(['review/code_repair.json','review/integration_tests.json','review/integration_fixture.json'])
 artifacts={name:sha(P/name) for name in paths};obj={'status':'frozen_complete','design_sha256':dh,'pilot_sha256':sha(P/'review/pilot_check.json'),'expected_keys':d['expected']['keys'],'artifact_sha256':artifacts};p=P/'CONFIG_FROZEN.json'
 if p.exists():
  if json.loads(p.read_text())!=obj:raise ValueError('frozen config or dependencies changed')
 else:atomic(p,obj)
 return obj,sha(p)
