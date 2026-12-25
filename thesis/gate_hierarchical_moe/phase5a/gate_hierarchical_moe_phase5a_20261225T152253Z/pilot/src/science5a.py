"""Independent complete registered scientific dependency-chain verification."""
import json
from pathlib import Path
import annual_lock5a,hmmfit5a,stageplan5a
from keys5a import KEYS

COUNTS={'upstream_packages':9,'crossed_cells':27,'hmm_selected':3,'hmm_attempts':9,'gates':108,'new_gates':54,'scoring_slopes':108,'annual':108,'inherited_annual':54,'new_annual':54,'linked':36,'daily':39456,'contrasts':10,'intervals':30}
def read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing scientific artifact '+str(p))
 return json.loads(p.read_text())
def validate(root,ctx,prior,check,*,fixture_lock=None):
 root=Path(root).resolve(strict=True)
 if ctx.guard() is not True or not callable(check):raise RuntimeError('scientific verification requires guard and stage validators')
 synthetic=False
 if fixture_lock is not None:
  import receipt5a
  production=Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase5a_20261225T152253Z'
  if production/'tmp' not in root.parents or receipt5a._scope(root)!='synthetic' or not callable(fixture_lock):raise ValueError('fixture lock forbidden in production')
  synthetic=True
 elif (root/'SYNTHETIC_ONLY').exists():raise ValueError('synthetic root requires isolated lock')
 design=root/'DESIGN_FROZEN.json';cfg=root/'CONFIG_FROZEN.json';pilot=root/'pilot/INTEGRATED_VERIFIED.json';d=read(design);c=read(cfg);p=read(pilot);dh=hmmfit5a.sha(design)
 if d.get('status')!='frozen_complete' or d.get('pipeline_integrated') is not True or c.get('status')!='frozen_complete' or c.get('design_sha256')!=dh or p.get('status')!='pass' or p.get('design_sha256')!=dh or c.get('pilot_sha256')!=hmmfit5a.sha(pilot):raise ValueError('invalid design, pilot or configuration')
 preceding=[]
 for step in stageplan5a.PLAN:
  if step.op=='science':break
  if synthetic and step.op=='rehearsal':continue
  preceding.append(step)
 if set(prior)!={x.name for x in preceding}:raise ValueError('incomplete scientific stage registry')
 verified={}
 for step in preceding:
  if ctx.guard() is not True:raise RuntimeError('guard lost during scientific audit')
  digest=check(step,verified)
  if not isinstance(digest,str) or len(digest)!=64 or digest!=prior[step.name]:raise ValueError('scientific stage changed '+step.name)
  verified[step.name]=digest
 lock=fixture_lock(root,dh) if synthetic else annual_lock5a.verify(root,dh,ctx.guard);report=read(root/'REPORT_VERIFIED.json')
 if report.get('status')!='pass' or report.get('synthetic_only') is not synthetic or report.get('design_sha256')!=dh or report.get('annual_lock_sha256')!=lock['sha256'] or report.get('counts')!={'annual':108,'linked':36,'daily':39456,'contrasts':10,'intervals':30}:raise ValueError('report verification mismatch')
 files={}
 def add(rel):
  p=root/rel
  if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe science input '+rel)
  files[rel]=hmmfit5a.sha(p)
 for rel in ('PROTOCOL.md','DESIGN_FROZEN.json','CODE_MANIFEST.json','CONFIG_FROZEN.json','pilot/INTEGRATED_VERIFIED.json',annual_lock5a.REL,'analysis/COMMIT.json','review/diagnostics/AGGREGATE.json','REPORT_VERIFIED.json'):add(rel)
 for rel,want in report['files'].items():
  add('review/'+rel)
  if files['review/'+rel]!=want:raise ValueError('report file changed '+rel)
 for step in preceding:add('receipts/stages/'+step.name+'.json')
 for f in (1,2,3):
  selected=read(root/'hmm'/f'fold{f}'/'SELECTED.json');filtered=read(root/'hmm'/f'fold{f}'/'FILTERED.json');rank=read(root/'hmm'/f'fold{f}'/'B_VALIDATION_RANKINGS.json')
  if selected.get('status')!='selected' or len(selected.get('attempts',[]))!=3 or hmmfit5a.select(selected['attempts'])['start']!=selected.get('selected_start') or filtered.get('status')!='pass_causal_filter' or rank.get('status')!='pass_pre_E_rankings' or len(rank.get('banks',[]))!=3:raise ValueError('HMM or ranking inventory incomplete')
 if sum(k.inherited for k in KEYS)!=54 or sum(not k.inherited for k in KEYS)!=54:raise ValueError('inheritance inventory')
 result={'status':'pass','design_sha256':dh,'config_sha256':hmmfit5a.sha(cfg),'pilot_sha256':hmmfit5a.sha(pilot),'annual_lock_sha256':lock['sha256'],'counts':COUNTS,'verified_prior_stages':len(verified),'files':files}
 if synthetic:result['scope']='synthetic-only'
 return result

def run(root,ctx,prior,check,*,fixture_lock=None):
 result=validate(root,ctx,prior,check,fixture_lock=fixture_lock);path=Path(root)/'SCIENCE_COMPLETE.json';hmmfit5a._write_once(path,(json.dumps(result,sort_keys=True,allow_nan=False)+'\n').encode());return result
