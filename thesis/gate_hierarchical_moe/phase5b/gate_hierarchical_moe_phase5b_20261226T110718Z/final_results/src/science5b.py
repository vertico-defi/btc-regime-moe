"""Seal the independently audited scientific deliverables before archiving."""
import json
from pathlib import Path
import annual_lock5b,fit_stage5b,report5b,store5b

def _read(p):
 p=Path(p).absolute()
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing scientific evidence')
 return json.loads(p.read_text())
def payload(root,design,guard,prior):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('lost resource guard')
 lock=annual_lock5b.verify(root,design,guard);report=report5b.verify(root,design,guard);analysis=_read(root/'analysis/registered/payload.json');diag=_read(root/'diagnostics/aggregate/payload.json');config=_read(root/'CONFIG_FROZEN.json');pilot=_read(root/'pilot/INTEGRATED_VERIFIED.json');recovery=_read(root/'pilot/RECOVERY_VERIFIED.json')
 if config.get('status')!='frozen_complete' or config.get('design_sha256')!=design or pilot.get('status')!='pass_real_integrated_pilot' or recovery.get('status')!='pass_real_recovery' or analysis.get('status')!='pass_registered_analysis' or diag.get('status')!='pass_diagnostics' or len(analysis.get('intervals',[]))!=33 or len(analysis.get('annual',[]))!=45 or len(analysis.get('linked',[]))!=15 or len(diag.get('cells',[]))!=9:raise ValueError('scientific completion prerequisites')
 files=['PROTOCOL.md','DESIGN_FROZEN.json','CODE_MANIFEST.json','CONFIG_FROZEN.json','pilot/INTEGRATED_VERIFIED.json','pilot/RECOVERY_VERIFIED.json','pilot/STORAGE_BUDGET.json','receipts/annual/ALL_VERIFIED.json','numeric/canonical.npz','numeric/CANONICAL_COMMIT.json','analysis/registered/COMMIT.json','diagnostics/aggregate/COMMIT.json','review/REPORT_MANIFEST.json']
 for name in prior:
  rel='receipts/stages/'+name+'.json'
  if not (root/rel).is_file():raise ValueError('missing preceding scientific stage '+name)
  files.append(rel)
 if len(files)!=len(set(files)):raise ValueError('duplicate scientific evidence')
 return {'status':'pass_scientific_completion','design_sha256':design,'annual_lock_sha256':lock['sha256'],'report_manifest_sha256':fit_stage5b.bytes_sha(root/'review/REPORT_MANIFEST.json'),'counts':{'expert_fits':18,'allocation_fits':6,'calibrations':36,'new_annual_accounts':108,'inherited_annual_accounts':18,'annual_accounts':126,'linked_accounts':42,'daily_return_observations':46032,'contrasts':11,'intervals':33},'verified_prior_stages':len(prior),'files':{name:fit_stage5b.bytes_sha(root/name) for name in sorted(files)},'scope':'scientific results only; archive and Git publication verified separately'}
def run(root,design,guard,prior):
 value=payload(root,design,guard,prior);store5b.put_once(Path(root)/'SCIENCE_COMPLETE.json',store5b.encode(value));return value
def verify(root,design,guard,prior):
 value=_read(Path(root)/'SCIENCE_COMPLETE.json')
 if value!=payload(root,design,guard,prior):raise ValueError('scientific completion evidence changed')
 return value
