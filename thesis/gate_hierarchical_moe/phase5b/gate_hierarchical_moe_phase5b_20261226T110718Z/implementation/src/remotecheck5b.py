"""Verify accepted Phase 5A publication independently in a private checkout."""
import hashlib,json,os,stat,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
from context5b import Context
ctx=Context();P5=ROOT.parent/'gate_hierarchical_moe_phase5a_20261225T152253Z';C=P5/'correction_v1';URL='https://github.com/vertico-defi/btc-regime-moe.git'
def cmd(cwd,*args,input_bytes=None):
 if not ctx.guard():raise RuntimeError('lost resource guard')
 p=subprocess.run(args,cwd=cwd,input=input_bytes,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=420,env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GH_PROMPT_DISABLED':'1'})
 if p.returncode:raise RuntimeError('Git operation failed: '+p.stderr.decode(errors='replace')[-700:])
 return p.stdout
def sha(b):return hashlib.sha256(b).hexdigest()
base=Path('/tmp')/('phase5b-publication-'+hashlib.sha256(str(ROOT).encode()).hexdigest()[:20]);checkout=base/'checkout'
if base.is_symlink():raise ValueError('unsafe checkout root')
base.mkdir(mode=0o700,exist_ok=True);st=base.stat()
if st.st_uid!=os.getuid() or st.st_mode&0o077:raise ValueError('checkout permissions')
if not checkout.exists():
 if any(base.iterdir()):raise ValueError('unrelated checkout contents')
 cmd(base,'git','clone','--filter=blob:none','--sparse','--single-branch','--branch','main',URL,'checkout');cmd(checkout,'git','sparse-checkout','set','thesis/publication','thesis/gate_hierarchical_moe/phase5a')
if checkout.is_symlink() or cmd(checkout,'git','remote','get-url','origin').decode().strip()!=URL or cmd(checkout,'git','branch','--show-current').decode().strip()!='main':raise ValueError('wrong checkout')
if cmd(checkout,'git','status','--porcelain','--untracked-files=all').strip():raise ValueError('checkout is not clean')
if not (checkout/'AGENTS.md').is_file() or not (checkout/'thesis/publication/README.md').is_file():raise ValueError('publication instructions unavailable')
cmd(checkout,'git','fetch','--no-tags','origin','refs/heads/main');head=cmd(checkout,'git','rev-parse','FETCH_HEAD').decode().strip();out={}
baseprefix='thesis/gate_hierarchical_moe/phase5a/'+P5.name+'/correction_v1/'
for label,commit,allow,prefix in [('correction','2d4c37bb8cd73363f8eaf8f702138a50538aadcc','publication_allowlist.json',baseprefix),('acceptance','113a6e0edb79469e5df4c269c2d5c1c75da24963','acceptance_allowlist.json',baseprefix+'acceptance/')]:
 cmd(checkout,'git','merge-base','--is-ancestor',commit,head);paths=json.loads((C/allow).read_text());actual=cmd(checkout,'git','ls-tree','-r','--name-only',commit,'--',prefix).decode().splitlines()
 if set(paths)!=set(actual) or sorted(cmd(checkout,'git','diff-tree','--no-commit-id','--name-only','-r',commit).decode().splitlines())!=sorted(paths):raise ValueError('remote scope mismatch '+label)
 manifest=json.loads(cmd(checkout,'git','show',commit+':'+prefix+'EXPORT_MANIFEST.json'))
 for name,item in manifest['files'].items():
  path=prefix+name;b=cmd(checkout,'git','show',commit+':'+path);oid=cmd(checkout,'git','hash-object','--stdin',input_bytes=b).decode().strip();actual_oid=cmd(checkout,'git','rev-parse',commit+':'+path).decode().strip()
  if len(b)!=item['bytes'] or sha(b)!=item['sha256'] or oid!=actual_oid:raise ValueError('remote blob mismatch '+path)
 if len(manifest['files'])+1!=len(paths):raise ValueError('remote manifest count')
 out[label]={'commit':commit,'verified_files':len(paths),'manifest_sha256':sha(cmd(checkout,'git','show',commit+':'+prefix+'EXPORT_MANIFEST.json'))}
result={'status':'pass_parent_remote_publication','utc':datetime.now(timezone.utc).isoformat(),'remote_head':head,'milestones':out,'checkout':'private isolated temporary checkout','protocol':'HTTPS'}
p=ROOT/'receipts/parent_publication.json'
with p.open('x') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(result,sort_keys=True),flush=True)
