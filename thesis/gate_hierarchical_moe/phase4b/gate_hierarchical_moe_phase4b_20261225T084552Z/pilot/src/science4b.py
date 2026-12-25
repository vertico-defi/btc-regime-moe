"""Final scientific inventory verification, without fitting or replaying.

run(root, ctx, prior, check) must be called only after every preceding stage has
committed. The provided checker is the production scheduler's stage-specific,
read-only verifier. It is called for every prerequisite in registered order.
"""
import hashlib,json,math,os,tempfile
from pathlib import Path
import annual_lock4b,diagnostic_stage4b,stageplan
from cross_keys import KEYS

COUNTS={'upstream_packages':9,'cells':27,'gates':108,'slopes':108,'annual':108,'inherited_annual':36,'new_annual':72,'linked':36,'daily':39456,'contrasts':20,'intervals':60}

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def require(ok,msg):
 if not ok:raise ValueError(msg)
def read(path):
 require(not path.is_symlink() and path.is_file() and path.resolve()==path,'unsafe/missing '+str(path))
 return json.loads(path.read_bytes())
def safe(root,name):
 p=root/name
 require(isinstance(name,str) and not Path(name).is_absolute() and '..' not in Path(name).parts and p.resolve()==p and p.is_file() and not p.is_symlink(),'unsafe artifact '+str(name))
 return p

def _gate_and_slope(root,parent,lock,key):
 row=lock[key.name]
 if key.inherited:
  forecast=parent/'forecasts'/key.upstream;fm=read(forecast/'COMMIT.json');gate=parent/'models'/key.upstream/key.condition/key.arm
  gm=read(gate/'COMMIT.json');require(sha(forecast/'COMMIT.json')==row['forecast_commit_sha256'] and sha(gate/'COMMIT.json')==fm['spec']['model_commits'][key.condition+'|'+key.arm],'inherited gate provenance')
  cp=forecast/'calibration.json';require(sha(cp)==fm['calibration_sha256'],'inherited calibration digest');cal=read(cp)['records'][key.condition+'|'+key.arm]
 else:
  forecast=root/'forecasts'/key.name;fm=read(forecast/'COMMIT.json');gate=root/'models'/key.name
  gm=read(gate/'COMMIT.json');require(sha(forecast/'COMMIT.json')==row['forecast_commit_sha256'] and sha(gate/'COMMIT.json')==fm['spec']['model_commit_sha256'],'new gate provenance')
  cp=forecast/'calibration.json';require(sha(cp)==fm['calibration_sha256'],'new calibration digest');cal=read(cp)
 require(gm.get('status')=='selected' and sha(gate/'selected.npz')==gm['selected_sha256'],'selected gate bytes')
 h=gm.get('history');best=gm.get('best_epoch');final=gm.get('final_epoch')
 require(isinstance(h,list) and isinstance(best,int) and isinstance(final,int) and 1<=best<=final==len(h)<=300,'selected gate history')
 require(isinstance(cal,dict) and cal.get('intercept')==0 and isinstance(cal.get('slope'),(int,float)) and math.isfinite(cal['slope']) and cal['slope']>0,'scoring calibration')

def validate(root,ctx,prior,check):
 root=Path(root).resolve(strict=True)
 require(not (root/'SYNTHETIC_ONLY').exists() and callable(ctx.guard) and ctx.guard() is True,'science requires guarded production')
 require(callable(check),'stage-specific validator required')
 design=root/'DESIGN_FROZEN.json';cfg=root/'CONFIG_FROZEN.json';pilot=root/'pilot/INTEGRATED_VERIFIED.json'
 d=read(design);c=read(cfg);p=read(pilot);dh=sha(design);ch=sha(cfg);ph=sha(pilot)
 require(d.get('status')=='frozen_complete' and d.get('pipeline_integrated') is True and c.get('status')=='frozen_complete' and p.get('status')=='pass','frozen/pilot state')
 require(c.get('design_sha256')==dh and c.get('pilot_sha256')==ph and p.get('design_sha256')==dh,'frozen/pilot identity')
 expected=[]
 for step in stageplan.PLAN:
  if step.op=='science':break
  expected.append(step)
 require(set(prior)=={s.name for s in expected},'incomplete preceding stage registry')
 verified={}
 for step in expected:
  require(ctx.guard() is True,'guard lost during scientific verification')
  v=check(step,verified);require(isinstance(v,str) and len(v)==64 and v==prior[step.name],'stage changed '+step.name);verified[step.name]=v
 evidence=annual_lock4b.verify(root,dh);att=read(root/annual_lock4b.ATTESTATION);locked={x['key']:x for x in att['records']}
 require(len(locked)==108 and evidence['counts']=={'accounts':108,'inherited':36,'new':72,'daily':39456},'annual lock inventory')
 parent=root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z'
 for k in KEYS:
  require(ctx.guard() is True,'guard lost during scientific verification')
  _gate_and_slope(root,parent,locked,k)
  diagnostic_stage4b._score(root,k,locked[k.name],evidence['sha256'],dh)
 diag=read(root/'review/diagnostics/AGGREGATE.json')
 require(diag.get('status')=='pass_post_account_diagnostics' and diag.get('design_sha256')==dh and diag.get('annual_lock_sha256')==evidence['sha256'] and diag.get('counts')=={'accounts':108,'matching_comparisons':108},'diagnostics identity')
 for name in ('matching_totals','gate_stability','reliability','trade_summary','expert_diversity','fit_diagnostics','prediction_summary','feature_support','fixed_benchmark','breakout_masks','expert_prediction'):
  require(isinstance(diag.get(name),list) and diag[name],'missing scientific diagnostic '+name)
 report=read(root/'REPORT_VERIFIED.json')
 require(report.get('status')=='pass' and report.get('synthetic_only') is False and report.get('design_sha256')==dh and report.get('counts')=={'annual_accounts':108,'linked_accounts':36,'daily':39456,'contrasts':20,'intervals':60},'report identity')
 for name,h in report['files'].items():require(sha(safe(root,'review/'+name))==h,'report artifact '+name)
 files={}
 def add(rel):
  q=safe(root,rel);files[rel]=sha(q)
 for rel in ('PROTOCOL.md','DESIGN_FROZEN.json','CODE_MANIFEST.json','CONFIG_FROZEN.json','pilot/INTEGRATED_VERIFIED.json',annual_lock4b.ATTESTATION,'review/diagnostics/AGGREGATE.json','REPORT_VERIFIED.json'):add(rel)
 for name in report['files']:add('review/'+name)
 for step in expected:add('receipts/stages/'+step.name+'.json')
 return {'status':'pass','design_sha256':dh,'config_sha256':ch,'pilot_sha256':ph,'counts':dict(COUNTS),'files':files,'annual_lock_sha256':evidence['sha256'],'verified_prior_stages':len(verified)}

def run(root,ctx,prior,check):
 root=Path(root).resolve(strict=True);result=validate(root,ctx,prior,check);path=root/'SCIENCE_COMPLETE.json'
 data=(json.dumps(result,sort_keys=True,allow_nan=False)+'\n').encode()
 if path.exists():
  require(not path.is_symlink() and path.read_bytes()==data,'existing science receipt changed')
 else:
  fd,tmp=tempfile.mkstemp(prefix='.science-',dir=root)
  try:
   with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
   os.link(tmp,path)
  finally:Path(tmp).unlink(missing_ok=True)
 return result
