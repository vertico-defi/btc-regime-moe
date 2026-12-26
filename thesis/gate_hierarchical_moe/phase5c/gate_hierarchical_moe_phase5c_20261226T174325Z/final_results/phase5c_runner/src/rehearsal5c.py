"""Run the actual downstream scheduler on an isolated synthetic predecessor."""
import json,secrets,shutil
from pathlib import Path
import fixture_build5c,freeze5c,parent_audit5c as auth,preinspect5c,scheduler5c,scope5c,store5c
def run(root,guard):
 root=Path(root).resolve(strict=True)
 if scope5c.fixture(root) or guard() is not True:raise ValueError('rehearsal must be launched by the production-root guarded worker')
 receipt=root/'receipts/SYNTHETIC_REHEARSAL_V2.json'
 if receipt.exists():
  v=json.loads(receipt.read_text())
  if v.get('status')!='pass_connected_synthetic_rehearsal' or v.get('protocol_sha256')!=auth.sha(root/'PROTOCOL.md'):raise ValueError('stale synthetic rehearsal receipt')
  fixture=Path(v['fixture_root']);scope5c.fixture(fixture)
  for name,want in v['source_sha256'].items():
   if auth.sha(root/name)!=want or auth.sha(fixture/name)!=want:raise ValueError('synthetic rehearsal source changed: '+name)
  for name,want in v['fixture_evidence_sha256'].items():
   if auth.sha(fixture/name)!=want:raise ValueError('synthetic rehearsal evidence changed: '+name)
  return v
 base=root/'tmp/rehearsal';base.mkdir(mode=0o700,parents=True,exist_ok=True);fixture=base/('fixture_'+secrets.token_hex(8));fixture.mkdir(mode=0o700);(fixture/'SYNTHETIC_ONLY').write_text('phase5c-synthetic-only-v1\n');scope5c.fixture(fixture)
 shutil.copyfile(root/'PROTOCOL.md',fixture/'PROTOCOL.md');shutil.copyfile(root/'space_budget.json',fixture/'space_budget.json');shutil.copytree(root/'phase5c_runner',fixture/'phase5c_runner',ignore=shutil.ignore_patterns('__pycache__','*.pyc'));shutil.copytree(root/'tests',fixture/'tests',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 for name in ('receipts','logs','tmp'): (fixture/name).mkdir(mode=0o700,exist_ok=True)
 scheduler5c.event(root,'synthetic_fixture','starting');fixture_build5c.create(fixture,guard);preinspect5c.run(fixture,guard);freeze5c.create(fixture,guard);result=scheduler5c.run(fixture,guard)
 if result.get('status')!='pass_downstream_pipeline' or result.get('scope')!='synthetic_only':raise ValueError('synthetic downstream scheduler incomplete')
 archive=json.loads((fixture/'ARCHIVE_VERIFIED.json').read_text())
 if archive.get('status')!='pass_independent_synthetic_archive_verification' or archive['independent'].get('status')!='pass_independent_phase5c_synthetic_review':raise ValueError('synthetic independent archive incomplete')
 for stage in ('implementation','pilot','final_results'):
  v=json.loads((fixture/'publication/receipts'/f'{stage}.json').read_text())
  if v.get('status')!='verified_synthetic_local_git' or v.get('network_isolation')!='bwrap-unshare-all':raise ValueError('synthetic local Git rehearsal incomplete')
 names=['receipts/FIXTURE_INPUTS.json','DESIGN_FROZEN.json','CONFIG_FROZEN.json','pilot/INTEGRATED_VERIFIED.json','pilot/RECOVERY_VERIFIED.json','receipts/PRODUCTION_ACCOUNTS.json','receipts/ACCOUNT_LOCK.json','receipts/SCORING_VERIFIED.json','receipts/INSPECTION_POST_PRODUCTION.json','SCIENCE_COMPLETE.json','ARCHIVE_VERIFIED.json']+[f'publication/receipts/{x}.json' for x in ('implementation','pilot','final_results')]+[f'receipts/stages/{x}.json' for x in scheduler5c.STAGES]
 source={p.relative_to(root).as_posix():auth.sha(p) for p in sorted((root/'phase5c_runner/src').glob('*.py'))};source.update({p.relative_to(root).as_posix():auth.sha(p) for p in sorted((root/'tests').glob('*.py'))});source['phase5c_runner/launch.sh']=auth.sha(root/'phase5c_runner/launch.sh')
 v={'status':'pass_connected_synthetic_rehearsal','scope':'synthetic_only','protocol_sha256':auth.sha(root/'PROTOCOL.md'),'fixture_root':str(fixture),'source_sha256':source,'fixture_evidence_sha256':{name:auth.sha(fixture/name) for name in names},'stage_count':len(scheduler5c.STAGES),'network_isolated_git_verified':True,'independent_archive_verified':True,'no_recursive_rehearsal':True};store5c.put_once(receipt,store5c.encode(v));scheduler5c.event(root,'synthetic_fixture','verified');return v
