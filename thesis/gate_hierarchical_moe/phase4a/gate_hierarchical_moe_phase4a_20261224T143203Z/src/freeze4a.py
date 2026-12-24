"""Freeze the fully implemented design only after integrated synthetic evidence."""
import json,os,platform,sys
from pathlib import Path
import numpy,scipy,torch,pyarrow
from inputs4a import ROOT,EX
from feature_stage4a import sha,atomic,MONTHS,validate_extractions
from registry4a import CONDITIONS,ARMS,SCREENS,BANK,contrasts,canonical_contrast

PROTOCOL='8f422d91eca742caee652eab42391f29339bf7aa746b5eb6b391c3319c01b664'

def freeze():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('design freeze requires the resource guard')
 protocol=ROOT/'PROTOCOL.md'
 if sha(protocol)!=PROTOCOL:raise ValueError('protocol identity mismatch')
 src=ROOT/'phase4a_runner/src';codes={p.name:sha(p) for p in sorted(src.glob('*.py'))};launcher=ROOT/'phase4a_runner/launch.sh';launch_hash=sha(launcher)
 for name in ('synthetic_verification.json','offline_fixture_verification.json','synthetic_end_to_end.json'):
  path=ROOT/name
  if not path.is_file():raise RuntimeError('missing integrated verification prerequisite '+name)
  data=json.loads(path.read_text())
  if data.get('status')!='pass' or data.get('code_sha256')!=codes:raise ValueError('verification does not match implementation '+name)
 if json.loads((ROOT/'offline_fixture_verification.json').read_text()).get('log_sha256')!=sha(ROOT/'logs/offline_fixture.log'):raise ValueError('offline fixture log changed')
 rehearsal=json.loads((ROOT/'synthetic_end_to_end.json').read_text())
 required={'feature_join','expert_fit','shared_bank','gate_fit','forecast','replay','recovery','account_store','evaluation','report','archive','mock_publication'}
 if rehearsal.get('synthetic_only') is not True or rehearsal.get('same_driver_graph') is not True or set(rehearsal.get('verified_components',[]))!=required or rehearsal.get('production_markers_created') is not False:raise ValueError('synthetic end-to-end rehearsal incomplete')
 validate_extractions()
 evidence=('preflight_anchors.json','common_support_identity.json','feature_summary.json','feature_boundaries.json','historical_forecast_parity.json','historical_scaler_parity.json','full_baseline_context.json','supervised_support.json','feature_numerical_check.json','grid_reader_pilot.json','historical_control_pilot.json','historical_p20_control_pilot.json','code_provenance.json','label_audit.json','extraction_recovery_precheck.json','synthetic_verification.json','offline_fixture_verification.json','synthetic_end_to_end.json')
 hashes={}
 for name in evidence:
  p=ROOT/name
  if not p.is_file():raise RuntimeError('missing scientific design evidence '+name)
  item=json.loads(p.read_text());status=item.get('status')
  if name=='feature_summary.json':
   if status!='provisional_features_constructed' or len(item.get('monthly',[]))!=49:raise ValueError('feature summary incomplete')
  elif status not in ('pass','authenticated'):raise ValueError('unverified design evidence '+name)
  hashes[name]=sha(p)
 amendments={}
 for amendment in sorted((ROOT/'amendments').glob('*/AMENDMENT.json')):
  record=json.loads(amendment.read_text());folder=amendment.parent
  if record.get('scientific_definition_changed') is not False or record.get('new_test_sha256')!=codes.get('test_freeze4a.py') or sha(folder/'DESIGN_FROZEN.json')!=record.get('prior_design_sha256') or sha(folder/'CODE_MANIFEST.json')!=record.get('prior_code_manifest_sha256'):raise ValueError('design repair amendment integrity mismatch')
  amendments[str(amendment.relative_to(ROOT))]=sha(amendment)
 label=json.loads((ROOT/'label_audit.json').read_text())
 if len(label.get('records',[]))!=3 or any(x.get('checked',0)<256 for x in label['records']):raise ValueError('independent label support incomplete')
 summary=json.loads((ROOT/'feature_summary.json').read_text());feature_months={x['month']:x['sha256'] for x in summary['monthly']}
 if set(feature_months)!=set(MONTHS):raise ValueError('feature month inventory')
 for month,want in feature_months.items():
  if sha(ROOT/'features'/f'{month}.npz')!=want:raise ValueError('feature data changed '+month)
 split=EX/'gate_hierarchical_moe/split_manifest.json'
 if sha(split)!='cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f':raise ValueError('split identity mismatch')
 text=protocol.read_text();dictionary=text.split('## 5. Frozen feature dictionary',1)[1].split('## 6. Learning and forecast contract',1)[0]
 reg={screen:{name:{'|'.join(k):v for k,v in canonical_contrast(terms).items()} for name,terms in contrasts(screen).items()} for screen in SCREENS}
 payload={'status':'frozen_complete','pipeline_integrated':True,'protocol_sha256':PROTOCOL,'code_sha256':codes,'launcher_sha256':launch_hash,'evidence_sha256':hashes,'amendment_sha256':amendments,'label_audit_sha256':hashes['label_audit.json'],'feature_months':feature_months,'feature_dictionary':dictionary,'folds':json.loads(split.read_text())['folds'],'seeds':[42,43,44],'conditions':list(CONDITIONS),'arms':list(ARMS),'screens':list(SCREENS),'bank_alias':BANK,'widths':{'X0':[9,5],'X1':[17,13],'X2':[17,21],'X3':[25,21]},'clock':{'exclusive_stop_ms':1767225600000,'purge_ms':600200,'common_support_sha256':json.loads((ROOT/'common_support_identity.json').read_text())['timestamp_sha256']},'optimisation':{'epochs':300,'patience':20,'min_improvement':1e-7,'batch':512,'optimizer':'Adam','lr':.001,'betas':[.9,.999],'eps':1e-8,'seed_mapping':'first 8 SHA-256 bytes of p3a|fold|seed|model|purpose|epoch modulo 2^63'},'model':{'experts':4,'expert_hidden':8,'gate_hidden':8,'nonlinearity':'tanh','mixture':'dense softmax','bootstrap_seed':20261219,'bootstrap_draws':5000,'blocks':[7,3,14]},'execution':{'screens':['native','.20'],'long':.55,'short':.45,'costs':0,'profit_barrier':.005,'timeout_ms':600000,'entry_delay_ms':100,'exit_delay_ms':100},'contrasts':reg,'primary':{'screen':'p20','contrast':'D_X2_minus_X1','block_days':7},'expected':{'cells':9,'banks':27,'experts':108,'gates':72,'calibrations':99,'annual_canonical':198,'annual_aliases':18,'linked_canonical':66,'daily_canonical':72336,'contrasts':44,'intervals':132},'versions':{'python':sys.version,'platform':platform.platform(),'numpy':numpy.__version__,'scipy':scipy.__version__,'torch':torch.__version__,'pyarrow':pyarrow.__version__}}
 inventory={'src/'+name:h for name,h in codes.items()};inventory['launch.sh']=launch_hash
 manifest=ROOT/'CODE_MANIFEST.json';path=ROOT/'DESIGN_FROZEN.json'
 if manifest.exists():
  if json.loads(manifest.read_text())!=inventory:raise ValueError('existing code manifest mismatch')
 else:atomic('CODE_MANIFEST.json',inventory)
 if path.exists():
  if json.loads(path.read_text())!=payload:raise ValueError('existing scientific design mismatch')
 else:atomic('DESIGN_FROZEN.json',payload)
 return sha(path)
