"""Publish explicitly incomplete sanitized implementation progress."""
import hashlib,json,os,re,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
url='https://github.com/vertico-defi/btc-regime-moe.git';base=Path('/tmp/gate-moe-expanded-publication-20261227');checkout=base/'checkout';base.mkdir(mode=0o700,parents=True,exist_ok=True)
if base.is_symlink() or base.stat().st_uid!=os.getuid() or base.stat().st_mode&0o077:raise ValueError('unsafe checkout root')
def command(cwd,*args):
 p=subprocess.run(args,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=420,env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GH_PROMPT_DISABLED':'1'})
 if p.returncode:raise RuntimeError('command failed '+args[0]+': '+re.sub(r'https?://\S+','[remote]',p.stderr.decode(errors='replace')[-1000:]))
 return p.stdout
if not checkout.exists():
 command(base,'git','clone','--quiet','--single-branch','--branch','main','--filter=blob:none','--sparse',url,'checkout');command(checkout,'git','sparse-checkout','set','thesis/publication','thesis/gate_hierarchical_moe/forward/expanded')
def git(*args):return command(checkout,'git',*args).decode().strip()
if git('remote','get-url','origin')!=url or git('remote','get-url','--push','origin')!=url or git('branch','--show-current')!='main' or git('status','--porcelain'):raise ValueError('unsafe publication checkout')
git('fetch','--no-tags','origin','refs/heads/main');remote=git('rev-parse','FETCH_HEAD')
if git('rev-parse','HEAD')!=remote:git('merge','--ff-only',remote)
for name,want in {'AGENTS.md':'629ec6a84cfeb46855dc436d93ba42625a868bf75d0c7d578fed4cb94793382b','thesis/publication/README.md':'b5fef9ee51cf60e3ab9ab60893cf6f5f47b104a5c8eb56a50c776f4ec4a9481b','thesis/publication/publish.py':'0015461f94d4a4c9081619269b78be1ee71e10684bb5c62da508dd1bbf48df87'}.items():
 if hashlib.sha256((checkout/name).read_bytes()).hexdigest()!=want:raise ValueError('publication workflow changed '+name)
prefix='thesis/gate_hierarchical_moe/forward/expanded/20261227/storage_efficiency_progress_3/';files={'PROTOCOL.md':ROOT/'PROTOCOL.md','README.md':ROOT/'README.md','ADDITIONAL_DISCOVERY.md':ROOT/'ADDITIONAL_DISCOVERY.md','TEST_PROVENANCE.md':ROOT/'TEST_PROVENANCE.md','moe':ROOT/'moe'};files.update({'source/'+p.name:p for p in sorted((ROOT/'src').glob('*.py'))});files.update({'tests/'+p.name:p for p in sorted((ROOT/'tests').glob('*.py'))});files.pop("ADDITIONAL_DISCOVERY.md",None);files["STORAGE_DESIGN.md"]=ROOT/"docs/STORAGE_DESIGN.md";payload={};manifest={}
for name,path in files.items():
 raw=path.read_bytes();text=raw.decode('utf-8').replace(str(ROOT),'<RUN>').replace(str(Path.home()),'<HOME>').replace('<PROJECT_ROOT>','<PROJECT_ROOT>').replace('<DOWNLOADS>','<DOWNLOADS>')
 if '\x00' in text or re.search(r'/ho' r'me/[^/\s]+|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}',text):raise ValueError('sensitive export '+name)
 data=text.encode();payload[name]=data;manifest[name]={'source_sha256':hashlib.sha256(raw).hexdigest(),'export_sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
payload['EXPORT_MANIFEST.json']=(json.dumps({'stage':'storage_efficiency_progress_3_incomplete','files':manifest,'excluded':['data','checkpoints','account records','archives','credentials','private paths']},sort_keys=True,indent=2)+'\n').encode()
for name,data in payload.items():
 path=checkout/(prefix+name);path.parent.mkdir(parents=True,exist_ok=True)
 if path.exists():raise ValueError('would overwrite export')
 path.write_bytes(data)
allow=ROOT/'publication/storage_efficiency_progress_3_allowlist.json';allow.parent.mkdir(mode=0o700,parents=True,exist_ok=True);allow.write_text(json.dumps(sorted(prefix+n for n in payload),indent=2)+'\n');args=(str(Path(sys.executable)),'-I','-B','thesis/publication/publish.py','--checkout',str(checkout),'--allowlist',str(allow));command(checkout,*args,'--dry-run');out=json.loads(command(checkout,*args,'--message','Publish latest incomplete Gate MoE live expansion progress'));commit=out['commit'];git('fetch','--no-tags','origin','refs/heads/main');head=git('rev-parse','FETCH_HEAD');expected={prefix+n for n in payload}
if git('ls-remote','--heads','origin','refs/heads/main').split()[0]!=head or git('merge-base',commit,head)!=commit or set(git('ls-tree','-r','--name-only',commit,'--',prefix).splitlines())!=expected or not set(git('diff','--name-only',commit+'^',commit).splitlines())<=expected:raise ValueError('remote scope or ancestry')
for name,data in payload.items():
 blob=command(checkout,'git','show',commit+':'+prefix+name)
 if len(blob)!=len(data) or hashlib.sha256(blob).digest()!=hashlib.sha256(data).digest():raise ValueError('remote blob '+name)
receipt={'status':'verified','stage':'storage_efficiency_progress_3_incomplete','commit':commit,'url':'https://github.com/vertico-defi/btc-regime-moe/commit/'+commit,'verified_files':len(payload),'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())};path=ROOT/'publication/STORAGE_EFFICIENCY_PROGRESS_3_VERIFIED.json';fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'w') as f:json.dump(receipt,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(receipt),flush=True)
