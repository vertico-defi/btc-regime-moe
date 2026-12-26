"""Read-only source reauthentication, verified test and design-freeze stages."""
import json,runpy
from pathlib import Path
import fit_stage5b,receipt5b,stageplan5b,store5b
from registry5b import Key
PROTOCOL='b1cf527887212445f84206786bc7934672326e11f58472830359206c36c322d4'
P5SCI='7fc0213ebff3e5b5d4bb8cff36223ff8c6db486b97930e902433ea1e07164ba0'
P4DESIGN='4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37'
P5ARCHIVE='144ded3011ab92ed9e6647396ba7f3e15fee5cf26a965a126b6c411e3125ec89'
OPS=frozenset(('authenticate','inherit','control','tests','freeze'))
def _read(p):
 p=Path(p).absolute()
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing initial evidence')
 return json.loads(p.read_text())
def _sources(root):
 kit=root/'phase5b_runner';entries=list((kit/'src').iterdir())
 if any(p.is_symlink() or not p.is_file() or p.suffix not in ('.py','.c') for p in entries):raise ValueError('unexpected source inventory')
 return {'launch.sh':fit_stage5b.bytes_sha(kit/'launch.sh'),**{'src/'+p.name:fit_stage5b.bytes_sha(p) for p in sorted(entries)}}
class Initial:
 def __init__(self,root,guard):self.root=Path(root).resolve(strict=True);self.guard=guard
 def _guard(self):
  if self.guard() is not True:raise RuntimeError('lost resource guard')
 def _authentication(self):
  self._guard();root=self.root;p4=root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';p5=root.parent/'gate_hierarchical_moe_phase5a_20261225T152253Z';pre=_read(root/'receipts/parent_preflight.json');design=p4/'DESIGN_FROZEN.json';science=p5/'SCIENCE_COMPLETE.json'
  if fit_stage5b.bytes_sha(root/'PROTOCOL.md')!=PROTOCOL or fit_stage5b.bytes_sha(design)!=P4DESIGN or fit_stage5b.bytes_sha(science)!=P5SCI or fit_stage5b.bytes_sha(p5/'correction_v1/phase5a_annual_correction_review_small.zip')!=P5ARCHIVE:raise ValueError('protocol or predecessor identity')
  acceptance=_read(p5/'correction_v1/AMENDED_ACCEPTANCE.json')
  if acceptance.get('status')!='PHASE5A_AMENDED_ACCEPTED' or acceptance.get('correction_acceptance_sha256')!=fit_stage5b.bytes_sha(p5/'correction_v1/CORRECTION_ACCEPTED.json') or acceptance.get('inspection_acceptance_sha256')!=fit_stage5b.bytes_sha(p5/'correction_v1/INSPECTION_ACCEPTED.json') or _read(p5/'correction_v1/INSPECTION_ACCEPTED.json').get('supported_command')!='bash inspection/inspect.sh':raise ValueError('Phase 5A amended acceptance')
  if pre.get('status')!='pass_parent_provenance_and_control_only' or pre.get('parent_annual_accounts')!=108 or pre.get('parent_linked_paths')!=36 or pre.get('parent_bootstrap_intervals')!=30 or pre.get('terminal_max_abs_error',1)>2e-10:raise ValueError('parent control receipt')
  parent=_read(science)
  for rel,want in parent['files'].items():
   self._guard()
   if fit_stage5b.bytes_sha(p5/rel)!=want:raise ValueError('parent scientific dependency changed '+rel)
  extracted=_read(root/'receipts/signal_extraction.json');d=_read(design);signals_sha=fit_stage5b.bytes_sha(root/'phase5b_runner/src/models5b.py');months={}
  if extracted.get('status')!='pass_preliminary_signal_extraction' or extracted.get('month_count')!=48 or extracted.get('rows')!=2040251 or extracted.get('implementation_sha256')!=signals_sha:raise ValueError('signal extraction summary')
  for year in range(2022,2026):
   for month in range(1,13):
    self._guard();name=f'{year:04d}-{month:02d}';receipt=root/'receipts/features'/f'{name}.json';v=_read(receipt);source=p4/'features'/f'{name}.npz';output=root/'features'/f'{name}.npz'
    if v.get('status')!='verified' or v.get('source_sha256')!=d['feature_months'][name] or v.get('implementation_sha256')!=signals_sha or fit_stage5b.bytes_sha(source)!=v['source_sha256'] or fit_stage5b.bytes_sha(output)!=v.get('output_sha256'):raise ValueError('feature provenance '+name)
    months[name]=fit_stage5b.bytes_sha(receipt)
  labels=[]
  for fold in (1,2,3):
   path=root/'receipts'/f'training_labels_fold{fold}.json';v=_read(path)
   if v.get('status')!='pass_pre_evaluation_label_join' or v.get('fold')!=fold or v.get('E_outcomes_accessed') is not False or v.get('output_sha256')!=fit_stage5b.bytes_sha(root/'labels'/f'fold{fold}.npz'):raise ValueError('training label provenance')
   labels.append(fit_stage5b.bytes_sha(path))
  feature=_read(root/'receipts/feature_audit.json');label=_read(root/'receipts/label_audit.json');legacy=_read(root/'receipts/legacy_accounts.json')
  if feature.get('status')!='pass_independent_feature_samples' or feature.get('checked_per_fold')!=256 or label.get('status')!='pass_bounded_label_audits' or label.get('checked')!=768 or label.get('evaluation_outcomes_accessed') is not False or legacy.get('status')!='pass_18_inherited_accounts' or legacy.get('accounts')!=18:raise ValueError('incomplete independent preflight audits')
  if len(feature.get('months',[]))!=4 or len(feature.get('receipts',[]))!=4 or len(label.get('receipts',[]))!=3:raise ValueError('independent audit inventory')
  for month,want in zip(feature['months'],feature['receipts']):
   path=root/'receipts'/f'feature_audit_{month}.json';v=_read(path)
   if fit_stage5b.bytes_sha(path)!=want or v.get('status')!='pass_feature_sample' or v.get('checked_per_fold')!=64 or v.get('signal_sha256')!=_read(root/'receipts/features'/f'{month}.json')['output_sha256'] or v.get('bounded_pre_2026') is not True:raise ValueError('feature audit provenance '+month)
  for fold,want in enumerate(label['receipts'],1):
   path=root/'receipts'/f'label_audit_fold{fold}.json';v=_read(path)
   if fit_stage5b.bytes_sha(path)!=want or v.get('status')!='pass_bounded_label_audit' or v.get('fold')!=fold or v.get('checked')!=256 or v.get('label_sha256')!=_read(root/'receipts'/f'training_labels_fold{fold}.json')['output_sha256'] or v.get('evaluation_outcomes_accessed') is not False:raise ValueError('label audit provenance fold '+str(fold))
  return {'status':'pass_authenticated_inputs','protocol_sha256':PROTOCOL,'parent_5a_science_sha256':P5SCI,'parent_4a_design_sha256':P4DESIGN,'parent_archive_sha256':P5ARCHIVE,'parent_preflight_sha256':fit_stage5b.bytes_sha(root/'receipts/parent_preflight.json'),'feature_audit_sha256':fit_stage5b.bytes_sha(root/'receipts/feature_audit.json'),'label_audit_sha256':fit_stage5b.bytes_sha(root/'receipts/label_audit.json'),'legacy_summary_sha256':fit_stage5b.bytes_sha(root/'receipts/legacy_accounts.json'),'month_receipts':months,'training_label_receipts':labels}
 def _inherit(self,key):
  self._guard()
  if not isinstance(key,Key) or not key.inherited:raise ValueError('inherited key required')
  p4=self.root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';audit=self.root/'receipts/legacy'/f'{key.name}.json';summary=_read(self.root/'receipts/legacy_accounts.json');v=_read(audit);directory=p4/'cells'/f'fold{key.fold}_seed{key.seed}'/'accounts'/('X1_F_p20' if key.policy=='OP' else 'X3_F_p20');forecast=p4/'forecasts'/f'fold{key.fold}_seed{key.seed}'/'COMMIT.json'
  if summary.get('receipts',{}).get(key.name)!=fit_stage5b.bytes_sha(audit) or v.get('status')!='pass_inherited_account_audit' or v.get('key')!=key.name or v.get('no_replay_executed') is not True or v.get('account_commit_sha256')!=fit_stage5b.bytes_sha(directory/'COMMIT.json') or v.get('account_sha256')!=fit_stage5b.bytes_sha(directory/'account.npz') or v.get('forecast_commit_sha256')!=fit_stage5b.bytes_sha(forecast):raise ValueError('inherited account provenance '+key.name)
  return v
 def _control(self):
  pre=_read(self.root/'receipts/parent_preflight.json')
  if (pre.get('parent_annual_accounts'),pre.get('parent_linked_paths'),pre.get('parent_bootstrap_intervals'),pre.get('bootstrap_draws_per_block'))!=(108,36,30,5000) or pre.get('terminal_max_abs_error',1)>2e-10:raise ValueError('parent numerical control')
  return {'status':'pass_parent_numeric_control','parent_preflight_sha256':fit_stage5b.bytes_sha(self.root/'receipts/parent_preflight.json'),'annual_accounts':108,'linked_paths':36,'intervals':30,'terminal_max_abs_error':pre['terminal_max_abs_error']}
 def _test_evidence(self):
  return {'status':'pass_guarded_automated_tests','source_sha256':_sources(self.root),'scope':'automated tests; connected rehearsal separately required'}
 def _freeze(self):
  self._guard();root=self.root;tests=_read(root/'receipts/tests/RESULT.json');rehearsal=_read(root/'receipts/rehearsal.json');inventory=_sources(root)
  if tests!=self._test_evidence() or rehearsal.get('status')!='pass_connected_synthetic_rehearsal' or rehearsal.get('scope')!='isolated_synthetic_only' or rehearsal.get('production_callbacks_exercised') is not True or rehearsal.get('recovery_verified') is not True or rehearsal.get('inspector_launcher_verified') is not True or rehearsal.get('offline_archive_verified') is not True or rehearsal.get('network_isolated_git_verified') is not True or rehearsal.get('synthetic_terminal_verified') is not True or rehearsal.get('source_sha256')!=inventory:raise ValueError('complete connected rehearsal is required before design freeze')
  if 'src/inspect5b.py' not in inventory or 'src/recovery_worker5b.py' not in inventory or 'src/offline_verify5b.py' not in inventory:raise ValueError('incomplete frozen operator and verification source')
  evidence={name:fit_stage5b.bytes_sha(root/name) for name in ('receipts/feature_audit.json','receipts/label_audit.json','receipts/rehearsal.json')}
  design={'status':'frozen_complete','scope':'production','pipeline_integrated':True,'connected_rehearsal':'pass','protocol_sha256':PROTOCOL,'source_sha256':inventory,'evidence_sha256':evidence,'parent_authentication_sha256':fit_stage5b.bytes_sha(root/'receipts/AUTHENTICATED.json'),'tests_sha256':fit_stage5b.bytes_sha(root/'receipts/tests/RESULT.json'),'stage_order':[s.name for s in stageplan5b.PLAN],'screen':'p20','costs':0,'reserved_start_ms':1767225600000,'upstream_seeds':[42,43,44],'gate_seed_axis':False,'scientific_definitions':'unchanged; see authenticated protocol'}
  store5b.put_once(root/'CODE_MANIFEST.json',store5b.encode(inventory));store5b.put_once(root/'DESIGN_FROZEN.json',store5b.encode(design));return design
 def _artifacts(self,step):
  if step.op=='authenticate':return ['receipts/AUTHENTICATED.json']
  if step.op=='inherit':return [f'receipts/legacy/{step.key.name}.json']
  if step.op=='control':return ['receipts/PARENT_CONTROL.json']
  if step.op=='tests':return ['receipts/tests/RESULT.json']
  if step.op=='freeze':return ['CODE_MANIFEST.json','DESIGN_FROZEN.json']
  raise ValueError('not an initial stage')
 def _validate(self,step,payload,root):
  if root!=self.root or set(payload.get('artifacts',{}))!=set(self._artifacts(step)):raise ValueError('initial receipt artifact mismatch')
  if step.op=='authenticate':
   if _read(root/'receipts/AUTHENTICATED.json')!=self._authentication():raise ValueError('authentication receipt changed')
  elif step.op=='inherit':self._inherit(step.key)
  elif step.op=='control':
   if _read(root/'receipts/PARENT_CONTROL.json')!=self._control():raise ValueError('control receipt changed')
  elif step.op=='tests':
   if _read(root/'receipts/tests/RESULT.json')!=self._test_evidence():raise ValueError('test evidence source changed')
  elif step.op=='freeze':
   d=_read(root/'DESIGN_FROZEN.json');m=_read(root/'CODE_MANIFEST.json')
   if d.get('status')!='frozen_complete' or d.get('source_sha256')!=m or m!=_sources(root) or d.get('protocol_sha256')!=PROTOCOL:raise ValueError('frozen implementation changed')
  else:raise ValueError('unknown initial check')
 def run(self,step,prior):
  if step.op=='authenticate':store5b.put_once(self.root/'receipts/AUTHENTICATED.json',store5b.encode(self._authentication()))
  elif step.op=='inherit':self._inherit(step.key)
  elif step.op=='control':store5b.put_once(self.root/'receipts/PARENT_CONTROL.json',store5b.encode(self._control()))
  elif step.op=='tests':
   runpy.run_path(str(self.root/'phase5b_runner/src/tests5b.py'),run_name='__main__');store5b.put_once(self.root/'receipts/tests/RESULT.json',store5b.encode(self._test_evidence()))
  elif step.op=='freeze':self._freeze()
  else:raise ValueError('not an initial stage')
  receipt5b.commit(self.root,step,prior,artifacts=self._artifacts(step),metadata={'stage':step.name},scientific_check=self._validate)
 def check(self,step,prior):return receipt5b.read_verified(self.root,step,prior,scientific_check=self._validate)
 def handlers(self):return {op:self.run for op in OPS}
