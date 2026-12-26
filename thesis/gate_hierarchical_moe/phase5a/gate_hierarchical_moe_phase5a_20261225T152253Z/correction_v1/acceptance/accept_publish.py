"""Publish sanitized acceptance receipts and bind the final amended status."""
import hashlib,json,os,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import publish5a,supervisor5a
from worker5a import Context
ctx=Context();sha=lambda b:hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text())
def command(cwd,*args,input_bytes=None):
 p=subprocess.run(args,cwd=cwd,input=input_bytes,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=420,env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GH_PROMPT_DISABLED':'1'})
 if p.returncode:raise RuntimeError('acceptance publication failed: '+p.stderr.decode(errors='replace')[-1000:])
 return p.stdout
correction=read(HERE/'CORRECTION_ACCEPTED.json');inspection=read(HERE/'INSPECTION_ACCEPTED.json');frozen=read(HERE/'ACCEPTANCE_PUBLICATION_SOURCE_FROZEN.json')
if correction['status']!='pass_correction_acceptance' or inspection['status']!='pass_inspection_amendment_acceptance' or frozen['status']!='frozen_acceptance_publication_source':raise ValueError('acceptance prerequisites')
for n,h in frozen['files'].items():
 if sha((HERE/n).read_bytes())!=h:raise ValueError('acceptance publisher changed '+n)
if frozen['acceptance_source_sha256']!=sha((HERE/'ACCEPTANCE_SOURCE_FROZEN.json').read_bytes()):raise ValueError('acceptance source identity')
checkout=publish5a._checkout_base(ROOT,create=False)/'checkout';prefix=publish5a._dest(ROOT)+'correction_v1/acceptance/';dest=checkout/prefix
if dest.exists() or dest.is_symlink():raise ValueError('preserve existing acceptance destination')
names=('CORRECTION_ACCEPTED.json','INSPECTION_ACCEPTED.json','ACCEPTANCE_SOURCE_FROZEN.json','ACCEPTANCE_PUBLICATION_SOURCE_FROZEN.json','accept.py','accept_guard.py','accept_publish.py','accept_publish_guard.py');payload={}
for name in names:
 p=HERE/name;b=publish5a.safe_text(p.read_bytes(),ROOT)
 if name.endswith('.json'):publish5a._assert_aggregate(json.loads(b))
 payload[name]=b
manifest={'schema':'phase5a-amended-acceptance-export-v1','files':{n:{'bytes':len(b),'sha256':sha(b)} for n,b in sorted(payload.items())},'scope':'additive correction and inspection acceptance; original command remains unavailable'};payload['EXPORT_MANIFEST.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode();dest.mkdir(parents=True,mode=0o700)
for name,b in payload.items():
 with (dest/name).open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
allow=HERE/'acceptance_allowlist.json';allow.write_text(json.dumps(sorted(prefix+n for n in payload))+'\n');args=('python3','-B','thesis/publication/publish.py','--checkout',str(checkout),'--allowlist',str(allow))
if not ctx.guard():raise RuntimeError('lost guard')
command(checkout,*args,'--dry-run');out=json.loads(command(checkout,*args,'--message','Verify Phase 5A correction acceptance'));commit=out['commit']
command(checkout,'git','fetch','--no-tags','origin','refs/heads/main');remote=command(checkout,'git','rev-parse','FETCH_HEAD').decode().strip();command(checkout,'git','merge-base','--is-ancestor',commit,remote)
expected=sorted(prefix+n for n in payload)
if out['status']=='published' and sorted(command(checkout,'git','diff-tree','--no-commit-id','--name-only','-r',commit).decode().splitlines())!=expected:raise ValueError('acceptance publication scope')
if set(command(checkout,'git','ls-tree','-r','--name-only',commit,'--',prefix).decode().splitlines())!=set(expected):raise ValueError('acceptance remote inventory')
for name,b in payload.items():
 if not ctx.guard():raise RuntimeError('lost guard')
 path=prefix+name;remote_bytes=command(checkout,'git','show',commit+':'+path);oid=command(checkout,'git','hash-object','--stdin',input_bytes=b).decode().strip();actual=command(checkout,'git','rev-parse',commit+':'+path).decode().strip()
 if sha(remote_bytes)!=sha(b) or oid!=actual:raise ValueError('acceptance blob mismatch '+name)
sample=supervisor5a.StrictProbe(ROOT,ROOT.parent).read()
if sample['alerts'] or sample['warnings'] or sample['monitor_count']!=1:raise RuntimeError('final live guard not confirmed')
result={'status':'PHASE5A_AMENDED_ACCEPTED','utc':datetime.now(timezone.utc).isoformat(),'scope':'annual reporting correction and authorized historical inspection amendment; original inspect command remains unavailable','correction_acceptance_sha256':sha((HERE/'CORRECTION_ACCEPTED.json').read_bytes()),'inspection_acceptance_sha256':sha((HERE/'INSPECTION_ACCEPTED.json').read_bytes()),'correction_source_freeze_sha256':sha((HERE/'SOURCE_FROZEN_v2.json').read_bytes()),'acceptance_source_freeze_sha256':sha((HERE/'ACCEPTANCE_SOURCE_FROZEN.json').read_bytes()),'acceptance_publication_source_sha256':sha((HERE/'ACCEPTANCE_PUBLICATION_SOURCE_FROZEN.json').read_bytes()),'original_science_sha256':correction['original_science_sha256'],'original_design_sha256':correction['original_design_sha256'],'archive_sha256':correction['archive_sha256'],'correction_commit':correction['publication_commit'],'acceptance_commit':commit,'remote_head':remote,'acceptance_exports_verified':len(payload),'supported_inspection_command':'bash inspection/inspect.sh','original_inspection_command':'unavailable','original_launcher_modified':False,'guard_alerts':[],'live_process_identity_confirmed':True,'live_data_inspected':False}
with (HERE/'AMENDED_ACCEPTANCE.json').open('x') as out:json.dump(result,out,sort_keys=True,indent=2);out.write('\n');out.flush();os.fsync(out.fileno())
print(json.dumps(result,sort_keys=True),flush=True)
