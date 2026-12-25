"""Final, fail-closed Phase 4B verification; never fits or replays models.

The caller is the physically supervised worker. Existing stage receipts are
re-read through the same stage-specific scientific validators used on resume.
"""
import hashlib,json,os,tempfile,time
from datetime import datetime,timezone
from pathlib import Path
import archive4b,guard4b,publish4b,stageplan

EXPECTED={'upstream_packages':9,'cells':27,'gates':108,'slopes':108,'annual':108,'inherited_annual':36,'new_annual':72,'linked':36,'daily':39456,'contrasts':20,'intervals':60}
PROTO='cd1f4fa0808d5d5cd03ec47d8f9def6758f9be8e323335086522558494e23e0c'

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def check(ok,msg):
 if not ok:raise ValueError(msg)
def read(root,name):
 p=root/name
 check(not p.is_symlink() and p.is_file() and p.resolve()==p and p.is_relative_to(root),'missing or unsafe '+name)
 return json.loads(p.read_bytes())
def file(root,name,digest):
 p=root/name
 check(not p.is_symlink() and p.is_file() and p.resolve()==p and p.is_relative_to(root),'missing or unsafe '+name)
 check(isinstance(digest,str) and len(digest)==64 and sha(p)==digest,'changed '+name)
 return p

def guard_evidence(root,ctx):
 check(ctx.guard() is True,'guard ownership')
 op=read(root,'operational.json');now=time.time()
 age=now-datetime.fromisoformat(op['utc']).timestamp()
 parent=guard4b.identity(ctx.pid);child=guard4b.identity(os.getpid())
 check(parent and child and (op.get('supervisor_pid'),op.get('supervisor_start_ticks'))==(ctx.pid,parent['ticks']) and (op.get('worker_pid'),op.get('worker_start_ticks'))==(os.getpid(),child['ticks']),'guard telemetry identity')
 check(0<=age<=30 and op.get('state')=='running' and not op['sample'].get('alerts'),'stale or unhealthy guard telemetry')
 log=root/'logs/health.jsonl';check(log.is_file() and not log.is_symlink(),'guard history missing')
 raw=log.read_bytes();rows=[json.loads(line) for line in raw.splitlines()]
 matches=[r for r in rows if (r.get('supervisor_pid'),r.get('supervisor_start_ticks'))==(ctx.pid,parent['ticks']) and (r.get('worker_pid'),r.get('worker_start_ticks'))==(os.getpid(),child['ticks'])]
 check(bool(matches),'guard history lacks worker identity')
 sample=guard4b.Probe(root,root.parent).read()
 check(not sample['alerts'] and not sample['warnings'] and sample['monitor_count']==1 and sample['monitor_pid'] and tuple(sample['swap_pages'])==tuple(op['sample']['swap_pages']),'final protective resource check')
 return {'status':'pass','scope':'OS process identity, resources and heartbeat stat only; live records unobserved','utc':datetime.now(timezone.utc).isoformat(),'supervisor_pid':ctx.pid,'supervisor_start_ticks':parent['ticks'],'worker_pid':os.getpid(),'worker_start_ticks':child['ticks'],'last_guard_record_utc':op['utc'],'health_prefix_bytes':len(raw),'health_prefix_sha256':hashlib.sha256(raw).hexdigest(),'matching_health_records':len(matches),'pauses':op['pauses'],'sample':sample}

def _revalidate_stages(root,ctx):
 # Stage hashes are anchored by the scientific receipt. This deliberately does
 # not reopen E labels, refit gates, replay accounts, or recompute bootstrap
 # draws when final verification or publication is retried.
 import audit_stage4b
 if ctx.guard() is not True:raise RuntimeError('guard ownership')
 return audit_stage4b.preceding(root,'verify_final')

def verify(root,ctx):
 root=Path(root).absolute()
 check(root.is_dir() and root.resolve()==root and not root.is_symlink() and not (root/'SYNTHETIC_ONLY').exists(),'invalid or synthetic run')
 check(callable(ctx.guard) and ctx.guard() is True,'physical guard required')
 check(sha(root/'PROTOCOL.md')==PROTO,'protocol identity')
 sc=read(root,'SCIENCE_COMPLETE.json');ar=read(root,'ARCHIVE_VERIFIED.json');design=read(root,'DESIGN_FROZEN.json');config=read(root,'CONFIG_FROZEN.json');pilot=read(root,'pilot/INTEGRATED_VERIFIED.json')
 check(sc.get('status')=='pass' and design.get('status')=='frozen_complete' and design.get('pipeline_integrated') is True and config.get('status')=='frozen_complete' and pilot.get('status')=='pass','incomplete prerequisite')
 for name,key in (('DESIGN_FROZEN.json','design_sha256'),('CONFIG_FROZEN.json','config_sha256'),('pilot/INTEGRATED_VERIFIED.json','pilot_sha256')):
  check(sc.get(key)==sha(root/name),'science dependency '+name)
 check(config.get('design_sha256')==sc['design_sha256'] and config.get('pilot_sha256')==sc['pilot_sha256'] and pilot.get('design_sha256')==sc['design_sha256'],'config/pilot identity')
 check(all(sc.get('counts',{}).get(k)==v for k,v in EXPECTED.items()),'scientific inventory')
 check(isinstance(sc.get('files'),dict) and bool(sc['files']),'scientific file manifest')
 for name,digest in sc['files'].items():file(root,name,digest)
 inventory=read(root,'CODE_MANIFEST.json');check(isinstance(inventory,dict) and 'launch.sh' in inventory,'code inventory')
 for name,digest in inventory.items():file(root,'phase4b_runner/'+name,digest)
 report=read(root,'REPORT_VERIFIED.json');check(report.get('status')=='pass' and report.get('synthetic_only') is False and report.get('design_sha256')==sc['design_sha256'],'report identity')
 for name,digest in report['files'].items():file(root,'review/'+name,digest)
 check(all(report.get('counts',{}).get(k)==v for k,v in {'annual_accounts':108,'linked_accounts':36,'daily':39456,'contrasts':20,'intervals':60}.items()),'report counts')
 check(ar.get('status')=='pass' and ar.get('science_sha256')==sha(root/'SCIENCE_COMPLETE.json') and ar.get('report_sha256')==sha(root/'REPORT_VERIFIED.json'),'archive receipt binding')
 ap=root/archive4b.NAME;check(str(ap)==ar.get('path') and ap.stat().st_size==ar.get('bytes') and sha(ap)==ar.get('sha256') and archive4b.verify_zip(ap)==ar.get('members'),'archive bytes')
 ind=ar.get('independent',{});check(ind.get('status')=='pass' and ind.get('network_isolated') is True and ind.get('latex_rebuilt') is True and all(ind.get(k)==v for k,v in {'annual_accounts':108,'linked_accounts':36,'canonical_daily':39456,'contrasts':20,'intervals':60}.items()),'archive independent verification')
 # This performs no fitting or replay. It re-reads all registered stage objects.
 stages=_revalidate_stages(root,ctx)
 git=publish4b.verify_all(root,guard_check=ctx.guard)
 check(git.get('status')=='pass' and set(git['milestones'])==set(publish4b.STAGES),'Git milestones')
 guard=guard_evidence(root,ctx);guard_path=root/'GUARD_FINAL.json'
 completion=root/'PHASE4B_COMPLETE.json'
 if completion.exists():
  old=read(root,'PHASE4B_COMPLETE.json')
  for name in ('SCIENCE_COMPLETE.json','ARCHIVE_VERIFIED.json','GITHUB_VERIFIED.json','GUARD_FINAL.json'):
   check(old['receipts'][name]==sha(root/name),'existing completion changed '+name)
  return old
 check(not guard_path.exists(),'unassociated preexisting guard evidence')
 fd,tmp=tempfile.mkstemp(prefix='.guard-final-',dir=root)
 try:
  with os.fdopen(fd,'w') as f:json.dump(guard,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
  os.link(tmp,guard_path)
 finally:Path(tmp).unlink(missing_ok=True)
 names=('SCIENCE_COMPLETE.json','ARCHIVE_VERIFIED.json','GITHUB_VERIFIED.json','GUARD_FINAL.json')
 result={'status':'PHASE4B_COMPLETE','protocol_sha256':PROTO,'receipts':{n:sha(root/n) for n in names},'stage_receipts_verified':len(stages)}
 fd,tmp=tempfile.mkstemp(prefix='.complete-',dir=root)
 try:
  with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
  os.link(tmp,completion)
 finally:Path(tmp).unlink(missing_ok=True)
 return result
