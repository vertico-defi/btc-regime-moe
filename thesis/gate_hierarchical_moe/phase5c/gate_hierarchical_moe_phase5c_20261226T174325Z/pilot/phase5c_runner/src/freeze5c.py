"""Fail-closed scientific design and dependency verification."""
import json,platform,sys
from pathlib import Path
import parent_audit5c as auth,scope5c,store5c
INVENTORY={'new_accounts':3,'inherited_accounts':18,'aliases':6,'linked_paths':9,'intervals':36}
def create(root,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 fixture=scope5c.fixture(root)
 if fixture:
  required={'receipts/FIXTURE_INPUTS.json':'pass_synthetic_fixture_inputs','receipts/INSPECTION_PRE_FREEZE_V2.json':'pass_pre_freeze_actual_inspector_cases','receipts/INSPECTION_PRE_FREEZE_INDEPENDENT_V2.json':'pass_pre_freeze_inspection_against_saved_arrays'}
 else:
  required={'receipts/PARENT_METADATA.json':'pass_parent_metadata_authentication','receipts/PARENT_ACCOUNTS.json':'pass_parent_forecast_and_account_commitments','receipts/PARENT_GRID_F1.json':'pass_parent_grid_validation','receipts/PARENT_GRID_F2.json':'pass_parent_grid_validation','receipts/PARENT_GRID_F3.json':'pass_parent_grid_validation','receipts/INSPECTION_PRE_FREEZE_V2.json':'pass_pre_freeze_actual_inspector_cases','receipts/INSPECTION_PRE_FREEZE_INDEPENDENT_V2.json':'pass_pre_freeze_inspection_against_saved_arrays','receipts/SYNTHETIC_REHEARSAL_V2.json':'pass_connected_synthetic_rehearsal','receipts/POSITIVE_CONTROLS.json':'pass_inherited_statistical_positive_controls','receipts/TRADE_POSITIVE_CONTROLS.json':'pass_inherited_2025_trade_positive_controls','receipts/TESTS_VERIFIED_V2.json':'pass_guarded_synthetic_tests','receipts/OPERATIONAL_INCIDENT_ACCEPTED.json':'accepted_operational_deviation'}
 for name,status in required.items():
  p=root/name
  if p.is_symlink() or not p.is_file() or json.loads(p.read_text()).get('status')!=status:raise ValueError('pre-freeze verification missing: '+name)
 sources={p.relative_to(root).as_posix():auth.sha(p) for p in sorted((root/'phase5c_runner/src').glob('*.py'))};sources.update({p.relative_to(root).as_posix():auth.sha(p) for p in sorted((root/'tests').glob('*.py'))});sources['phase5c_runner/launch.sh']=auth.sha(root/'phase5c_runner/launch.sh')
 if fixture:
  for name,want in sources.items():
   if auth.sha(auth.ROOT/name)!=want:raise ValueError('fixture source differs from production implementation: '+name)
 else:
  tests=json.loads((root/'receipts/TESTS_VERIFIED_V2.json').read_text())
  if tests.get('source_sha256')!=sources:raise ValueError('test evidence does not bind current source')
  inspection=json.loads((root/'receipts/INSPECTION_PRE_FREEZE_V2.json').read_text())
  for key,path in (('inspector','phase5c_runner/src/inspect5c.py'),('numerics','phase5c_runner/src/numerics5c.py'),('parent_audit','phase5c_runner/src/parent_audit5c.py'),('parent_accounts','phase5c_runner/src/parent_accounts5c.py')):
   if inspection['module_sources_sha256'].get(key)!=sources[path]:raise ValueError('inspection evidence does not bind current source: '+key)
 code=root/'CODE_MANIFEST.json';store5c.put_once(code,store5c.encode(sources))
 d={'status':'frozen_complete','scope':'synthetic_only' if fixture else 'production','protocol_sha256':auth.sha(root/'PROTOCOL.md'),'code_manifest_sha256':auth.sha(code),'source_sha256':sources,'verification_sha256':{n:auth.sha(root/n) for n in required},'inventory':INVENTORY,'policy_order':['E1','K6N','K6'],'substitution':'replace E5 probability with exactly 0.5 while retaining the serialized E5 weight','screen':'p20','cutoff':.2,'costs':0,'reserved_start_ms':1767225600000,'bootstrap':{'seed':20261219,'blocks':[7,3,14],'batches':50,'draws_per_batch':100},'interpreter':str(Path(sys.executable).resolve()),'python_version':platform.python_version(),'operational_incident':'Before freeze, an explicit py_compile syntax check briefly created bytecode within this new workspace despite -B; those files were immediately removed. No prior experiment or installed environment was changed.'}
 store5c.put_once(root/'DESIGN_FROZEN.json',store5c.encode(d));return d
def verify(root):
 root=Path(root).resolve(strict=True);path=root/'DESIGN_FROZEN.json'
 if path.is_symlink() or not path.is_file():raise ValueError('Phase 5C scientific design has not been frozen')
 d=json.loads(path.read_text())
 if d.get('status')!='frozen_complete' or d.get('protocol_sha256')!=auth.sha(root/'PROTOCOL.md') or d.get('inventory')!=INVENTORY or d.get('code_manifest_sha256')!=auth.sha(root/'CODE_MANIFEST.json'):raise ValueError('invalid scientific design')
 for name,digest in d['source_sha256'].items():
  p=root/name
  if p.is_symlink() or not p.is_file() or auth.sha(p)!=digest:raise ValueError('frozen implementation changed: '+name)
  if scope5c.fixture(root) and auth.sha(auth.ROOT/name)!=digest:raise ValueError('fixture source differs from running implementation: '+name)
 for name,digest in d['verification_sha256'].items():
  p=root/name
  if p.is_symlink() or not p.is_file() or auth.sha(p)!=digest:raise ValueError('frozen verification evidence changed: '+name)
 fixture=scope5c.fixture(root)
 if fixture and d.get('scope')!='synthetic_only':raise ValueError('synthetic design scope missing')
 if not fixture and d.get('scope')!='production':raise ValueError('production design scope missing')
 required={'receipts/FIXTURE_INPUTS.json','receipts/INSPECTION_PRE_FREEZE_V2.json','receipts/INSPECTION_PRE_FREEZE_INDEPENDENT_V2.json'} if fixture else {'receipts/PARENT_METADATA.json','receipts/PARENT_ACCOUNTS.json','receipts/PARENT_GRID_F1.json','receipts/PARENT_GRID_F2.json','receipts/PARENT_GRID_F3.json','receipts/INSPECTION_PRE_FREEZE_V2.json','receipts/INSPECTION_PRE_FREEZE_INDEPENDENT_V2.json','receipts/SYNTHETIC_REHEARSAL_V2.json','receipts/POSITIVE_CONTROLS.json','receipts/TRADE_POSITIVE_CONTROLS.json','receipts/TESTS_VERIFIED_V2.json','receipts/OPERATIONAL_INCIDENT_ACCEPTED.json'}
 if not required.issubset(d['verification_sha256']):raise ValueError('incomplete pre-freeze evidence')
 return auth.sha(path)
