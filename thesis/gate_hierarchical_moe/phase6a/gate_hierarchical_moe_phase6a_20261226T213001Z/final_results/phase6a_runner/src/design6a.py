"""Fail-closed design seal. Never allow real fitting before all registered checks."""
import hashlib,json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));import scope6a
PROTOCOL='c4f8f0a541258d8fbaa8d75c9a65a74b6e8b735a0a44be5c991fee6ed3f3b365'
REQUIRED={'OPERATIONAL_INCIDENT_ACCEPTED.json':'accepted_operational_deviation','PARENT_MANIFESTS.json':'pass_parent_archive_manifests_acceptance_and_frozen_source','HMM_PARENT_BINDINGS.json':'pass_parent_hmm_clock_and_array_bindings','HMM_INDEPENDENT_FORWARD.json':'pass_independent_hmm_forward_and_scaler','HMM_EMISSION_AUDIT.json':'pass_independent_hmm_emission_audit','SIGNAL_BINDINGS_SAMPLED.json':'pass_monthly_signal_bindings_and_samples','LABEL_SAMPLES.json':'pass_pre_evaluation_labels_and_independent_hit_samples','ORIGINAL_SCALES.json':'pass_original_signal_scales','F6_PARENT_CONTROL.json':'pass_parent_F6_reconstruction_and_account_positive_control','F6_GRID_INDEPENDENT.json':'pass_nine_f6_account_grid_validations','BREAKOUT_PARITY.json':'pass_nine_upstream_breakout_parity','P5C_SHARPE_CONTROL.json':'pass_reproduced_5c_paired_sharpe','P5C_TIE_AUDIT.json':'pass_parent_5c_scoring_tie_audit','SYNTHETIC_END_TO_END_V2.json':'pass_full_connected_synthetic_rehearsal','PRE_FREEZE_INSPECTION.json':'pass_actual_shell_inspection','DETACHED_LAUNCHER_TEST_V2.json':'pass_actual_detached_launcher','SOURCE_TESTS.json':'pass_guarded_source_bound_tests'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def sources(root):
 return {p.relative_to(root).as_posix():sha(p) for p in sorted([*(root/'phase6a_runner/src').glob('*.py'),*(root/'tests').glob('*.py'),root/'phase6a_runner/launch.sh'])}
def seal(root,guard):
 root=Path(root).resolve(strict=True)
 if root!=ROOT or guard() is not True:raise RuntimeError('real resource guard and run root required')
 if sha(root/'PROTOCOL.md')!=PROTOCOL:raise ValueError('protocol mismatch')
 receipts={}
 required={'FIXTURE_INPUTS.json':'pass_synthetic_fixture_inputs','PRE_FREEZE_INSPECTION.json':'pass_actual_shell_inspection','SOURCE_TESTS.json':'pass_guarded_source_bound_tests'} if scope6a.fixture(root) else REQUIRED
 for name,status in required.items():
  p=root/'receipts'/name
  if p.is_symlink() or not p.is_file() or json.loads(p.read_text()).get('status')!=status:raise ValueError('required verified pre-freeze evidence missing: '+name)
  receipts[name]=sha(p)
 source=sources(root)
 if scope6a.fixture(root) and source!=sources(scope6a.production_root(root)):raise ValueError('fixture implementation differs from production source')
 tests=json.loads((root/'receipts/SOURCE_TESTS.json').read_text());rehearsal={} if scope6a.fixture(root) else json.loads((root/'receipts/SYNTHETIC_END_TO_END_V2.json').read_text());inspection=json.loads((root/'receipts/PRE_FREEZE_INSPECTION.json').read_text());launcher={} if scope6a.fixture(root) else json.loads((root/'receipts/DETACHED_LAUNCHER_TEST_V2.json').read_text())
 checks=(('tests',tests),('inspection',inspection)) if scope6a.fixture(root) else (('tests',tests),('rehearsal',rehearsal),('inspection',inspection),('launcher',launcher))
 for name,receipt in checks:
  if receipt.get('source_sha256')!=source:raise ValueError('stale source-bound '+name)
 if not scope6a.fixture(root):
  fixture=Path(rehearsal['fixture_root']).resolve(strict=True)
  if not scope6a.fixture(fixture) or scope6a.production_root(fixture)!=root or not rehearsal.get('network_isolated_git_verified') or not rehearsal.get('independent_archive_verified'):raise ValueError('invalid synthetic rehearsal scope')
  for name,digest in rehearsal['fixture_evidence_sha256'].items():
   p=fixture/name
   if p.is_symlink() or not p.is_file() or sha(p)!=digest:raise ValueError('synthetic rehearsal evidence changed '+name)
 manifest=root/'CODE_MANIFEST.json';data=(json.dumps(source,sort_keys=True,indent=2)+'\n').encode();fd=os.open(manifest,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
 design={'status':'frozen_complete','scope':'synthetic_only' if scope6a.fixture(root) else 'production','protocol_sha256':PROTOCOL,'code_manifest_sha256':sha(manifest),'source_sha256':source,'receipt_sha256':receipts,'policy_order':['G','GC','H','S','P'],'seeds':[42,43,44],'folds':[1,2,3],'inventory':{'accounts':45,'linked_accounts':15,'daily_records':16440,'intervals':42},'reserved_start_ms':1767225600000,'role_separation':'W gain fit; C GC alpha; evaluation scoring only after all account locks','scientific_definitions':'PROTOCOL.md sections 4–9'};path=root/'DESIGN_FROZEN.json';fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(design,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 return design

def verify(root):
 root=Path(root).resolve(strict=True);p=root/'DESIGN_FROZEN.json'
 if root!=ROOT or p.is_symlink() or not p.is_file():raise ValueError('verified scientific design required before real fit')
 d=json.loads(p.read_text())
 if d.get('status')!='frozen_complete' or d.get('protocol_sha256')!=PROTOCOL or sha(root/'PROTOCOL.md')!=PROTOCOL or sha(root/'CODE_MANIFEST.json')!=d.get('code_manifest_sha256') or d.get('source_sha256')!=sources(root) or json.loads((root/'CODE_MANIFEST.json').read_text())!=d['source_sha256'] or set(d['receipt_sha256'])!=set({'FIXTURE_INPUTS.json','PRE_FREEZE_INSPECTION.json','SOURCE_TESTS.json'} if scope6a.fixture(root) else REQUIRED) or d.get('scope')!=('synthetic_only' if scope6a.fixture(root) else 'production'):raise ValueError('frozen design or implementation changed')
 for name,digest in d['receipt_sha256'].items():
  q=root/'receipts'/name
  if q.is_symlink() or sha(q)!=digest or json.loads(q.read_text()).get('status')!=({'FIXTURE_INPUTS.json':'pass_synthetic_fixture_inputs','PRE_FREEZE_INSPECTION.json':'pass_actual_shell_inspection','SOURCE_TESTS.json':'pass_guarded_source_bound_tests'} if scope6a.fixture(root) else REQUIRED)[name]:raise ValueError('frozen evidence changed '+name)
 return sha(p)
