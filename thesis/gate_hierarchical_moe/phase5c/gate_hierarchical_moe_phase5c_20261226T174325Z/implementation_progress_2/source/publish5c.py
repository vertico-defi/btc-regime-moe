"""Scoped immutable, sanitized Phase 5C publication and local Git rehearsal."""
import hashlib,json,os,re,subprocess,tempfile,time
from pathlib import Path,PurePosixPath
import freeze5c,parent_audit5c as auth,scope5c,store5c
URL='https://github.com/vertico-defi/btc-regime-moe.git';STAGES=('implementation','pilot','final_results')
RULES={'AGENTS.md':'629ec6a84cfeb46855dc436d93ba42625a868bf75d0c7d578fed4cb94793382b','thesis/publication/README.md':'b5fef9ee51cf60e3ab9ab60893cf6f5f47b104a5c8eb56a50c776f4ec4a9481b','thesis/publication/publish.py':'0015461f94d4a4c9081619269b78be1ee71e10684bb5c62da508dd1bbf48df87'}
def sha(b):return hashlib.sha256(b).hexdigest()
def command(cwd,*args):
 p=subprocess.run(args,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=420,env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GH_PROMPT_DISABLED':'1'})
 if p.returncode:
  lines=p.stderr.decode(errors='replace').strip().splitlines();reason=re.sub(r'https?://\S+','[remote]',lines[-1])[:220] if lines else 'exit '+str(p.returncode);raise RuntimeError(args[0]+' '+reason)
 return p.stdout
def safe(raw,root):
 text=raw.decode('utf-8').replace(str(root),'<RUN>').replace(str(Path.home()),'<HOME>').replace('<PROJECT_ROOT>','<PROJECT_ROOT>').replace('<DOWNLOADS>','<DOWNLOADS>')
 if '\x00' in text or re.search(r'/ho' r'me/[^/\s]+|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}',text):raise ValueError('sensitive export text')
 return text.encode()
def dest(root):
 if scope5c.fixture(root):return 'synthetic/phase5c_rehearsal/'+root.name+'/'
 if not re.fullmatch(r'gate_hierarchical_moe_phase5c_[0-9]{8}T[0-9]{6}Z',root.name) or (root/'SYNTHETIC_ONLY').exists():raise ValueError('invalid production publication root')
 return 'thesis/gate_hierarchical_moe/phase5c/'+root.name+'/'
def prepare(root,stage):
 root=Path(root).resolve(strict=True);fixture=scope5c.fixture(root);design=freeze5c.verify(root)
 if stage not in STAGES:raise ValueError('invalid publication stage')
 d=json.loads((root/'DESIGN_FROZEN.json').read_text());payload={};sources={}
 def add(name,path):
  name=str(PurePosixPath(name));path=Path(path).absolute()
  if PurePosixPath(name).is_absolute() or '..' in PurePosixPath(name).parts or name in payload or path.is_symlink() or not path.is_file() or path.stat().st_size>5*1024*1024:raise ValueError('unsafe export '+name)
  raw=path.read_bytes();data=safe(raw,root);payload[name]=data;sources[name]={'source_sha256':sha(raw),'export_sha256':sha(data),'source_bytes':len(raw),'export_bytes':len(data),'sanitization':'none' if raw==data else 'private path redaction'}
 def aggregate(name,value,path):
  raw=Path(path).read_bytes();data=(json.dumps(value,sort_keys=True,allow_nan=False,indent=2)+'\n').encode();payload[name]=data;sources[name]={'source_sha256':sha(raw),'export_sha256':sha(data),'source_bytes':len(raw),'export_bytes':len(data),'sanitization':'aggregate-only projection'}
 for name in ('PROTOCOL.md','DESIGN_FROZEN.json','CODE_MANIFEST.json'):add(name,root/name)
 for name,want in sorted(d['source_sha256'].items()):
  if auth.sha(root/name)!=want:raise ValueError('frozen export source changed')
  add(name,root/name)
 if stage in ('pilot','final_results'):
  for name,status in (('pilot/INTEGRATED_VERIFIED.json','pass_integrated_real_pilot'),('pilot/RECOVERY_VERIFIED.json','pass_real_pilot_recovery'),('pilot/STORAGE_BUDGET.json','pass_pilot_measured_storage_budget')):
   p=root/name;v=json.loads(p.read_text())
   if v.get('status')!=status:raise ValueError('pilot publication prerequisite')
   keep={k:v[k] for k in ('status','days','scope','recovered_matches_pilot','second_resume_new_replays','corrupted_commit_rejected','estimated_remaining_peak_bytes','protected_reserve_bytes','inherited_guard_overhead_bytes','shortfall_bytes') if k in v};aggregate(name,keep,p)
  add('CONFIG_FROZEN.json',root/'CONFIG_FROZEN.json')
 if stage=='final_results':
  science=json.loads((root/'SCIENCE_COMPLETE.json').read_text());expected='pass_phase5c_synthetic_science' if fixture else 'pass_phase5c_science'
  if science.get('status')!=expected:raise ValueError('science publication prerequisite')
  add('review/REPORT.md',root/'review/REPORT.md');add('review/thesis/phase5c.tex',root/'review/thesis/phase5c.tex');add('review/figure_sources/report5c.py',root/'review/figure_sources/report5c.py');add('review/CONTROL_SPEC.json',root/'review/CONTROL_SPEC.json')
  for name in ('annual','linked'):
   p=root/'review/tables'/f'{name}.json';rows=json.loads(p.read_text());groups={}
   for row in rows:
    k=(row.get('year'),row['policy']);groups.setdefault(k,[]).append(row)
   out=[]
   for (year,policy),group in sorted(groups.items(),key=lambda x:(x[0][0] or 0,x[0][1])):
    if len(group)!=3:raise ValueError('seed aggregation inventory')
    x={'policy':policy,'seed_count':3}
    if year is not None:x['year']=year
    for metric in ('gross_return','sharpe','max_drawdown','turnover'):
     values=[v[metric] for v in group];x[metric]=sum(values)/3 if all(v is not None for v in values) else None
    out.append(x)
   aggregate('review/tables/'+name+'.json',out,p)
  p=root/'review/tables/intervals.json';aggregate('review/tables/intervals.json',json.loads(p.read_text()),p)
  p=root/'review/tables/diagnostics.json';diag=json.loads(p.read_text());cells=diag['cells'];summary={'seed_count':len(cells),'changed_calls':sum(c['changed_calls'] for c in cells),'neutral_E5_changed_calls':sum(c['neutral_E5_changed_calls'] for c in cells),'pairs':{}}
  for name in ('I','M','T'):
   fields=('left_fills','right_fills','common_same_side','simultaneous_opposite','left_only','right_only');summary['pairs'][name]={k:sum(c['pairs'][name][k] for c in cells) for k in fields}
  aggregate('review/tables/diagnostics_aggregate.json',summary,p)
 manifest={'stage':stage,'status':'synthetic_only' if fixture else ('science_complete' if stage=='final_results' else 'incomplete'),'design_sha256':design,'files':sources,'excluded':['data','daily arrays','individual account records','trades','checkpoints','credentials','archives','PDFs','private logs'],'manifest_counted_separately':True};payload['EXPORT_MANIFEST.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode();snapshot=root/'publication/snapshots'/stage
 for name,data in sorted(payload.items()):store5c.put_once(snapshot/name,data)
 actual={p.relative_to(snapshot).as_posix() for p in snapshot.rglob('*') if p.is_file()}
 if actual!=set(payload):raise ValueError('immutable export snapshot inventory')
 names=[dest(root)+stage+'/'+name for name in sorted(payload)];store5c.put_once(root/'publication'/f'{stage}_allowlist.json',store5c.encode(names));return payload
def _fixture_git(root,stage,payload):
 base=root/'publication/local_git';base.mkdir(mode=0o700,parents=True,exist_ok=True);work=base/'work';bare=base/'origin.git'
 prefix=['bwrap','--unshare-all','--die-with-parent','--ro-bind','/usr','/usr','--ro-bind','/bin','/bin','--ro-bind','/lib','/lib','--ro-bind','/lib64','/lib64','--ro-bind','/etc','/etc','--bind',str(base),'/fixture','--tmpfs','/tmp','--proc','/proc','--dev','/dev','--chdir','/fixture','--setenv','HOME','/tmp','--setenv','PATH','/usr/bin:/bin','--setenv','GIT_CONFIG_NOSYSTEM','1','--setenv','GIT_CONFIG_GLOBAL','/dev/null','--','git']
 def git(*args):return command(root,*prefix,*args)
 if not bare.exists():
  git('init','--bare','/fixture/origin.git');git('init','-b','main','/fixture/work');git('-C','/fixture/work','config','user.name','Synthetic Fixture');git('-C','/fixture/work','config','user.email','fixture@example.invalid');git('-C','/fixture/work','remote','add','origin','/fixture/origin.git')
 prefix_path=dest(root)+stage+'/'
 receipt=root/'publication/receipts'/f'{stage}.json'
 if receipt.exists():
  old=json.loads(receipt.read_text());commit=old.get('commit')
  if old.get('status')!='verified_synthetic_local_git' or old.get('stage')!=stage or old.get('verified_files')!=len(payload):raise ValueError('synthetic publication receipt mismatch')
  for name,data in payload.items():
   blob=git('-C','/fixture/work','show',commit+':'+prefix_path+name)
   if len(blob)!=len(data) or sha(blob)!=sha(data):raise ValueError('synthetic remote blob mismatch')
  return old
 for name,data in payload.items():
  p=work/(prefix_path+name);p.parent.mkdir(parents=True,exist_ok=True);store5c.put_once(p,data)
 git('-C','/fixture/work','add','--',prefix_path);git('-C','/fixture/work','commit','-m','Synthetic fixture '+stage);git('-C','/fixture/work','push','origin','main');git('-C','/fixture/work','fetch','origin','refs/heads/main');commit=git('-C','/fixture/work','rev-parse','FETCH_HEAD').decode().strip()
 for name,data in payload.items():
  blob=git('-C','/fixture/work','show',commit+':'+prefix_path+name)
  if len(blob)!=len(data) or sha(blob)!=sha(data):raise ValueError('synthetic remote blob mismatch')
 return {'status':'verified_synthetic_local_git','stage':stage,'commit':commit,'verified_files':len(payload),'network_isolation':'bwrap-unshare-all','scope':'synthetic_only'}
def publish(root,stage,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 payload=prepare(root,stage)
 if scope5c.fixture(root):result=_fixture_git(root,stage,payload);store5c.put_once(root/'publication/receipts'/f'{stage}.json',store5c.encode(result));return result
 base=Path('/tmp')/('phase5c-publication-'+root.name.rsplit('_',1)[-1]);checkout=base/'checkout'
 if not base.exists():base.mkdir(mode=0o700)
 if base.is_symlink() or not base.is_dir() or base.stat().st_uid!=os.getuid() or base.stat().st_mode&0o077:raise ValueError('private publication checkout unavailable')
 if not checkout.exists():command(base,'git','clone','--quiet','--single-branch','--branch','main','--filter=blob:none','--sparse',URL,'checkout');command(checkout,'git','sparse-checkout','set','thesis/publication','thesis/gate_hierarchical_moe/phase5c')
 def git(*args):return command(checkout,'git',*args).decode().strip()
 if git('remote','get-url','origin')!=URL or git('remote','get-url','--push','origin')!=URL or git('branch','--show-current')!='main':raise ValueError('unexpected publication remote')
 for name,want in RULES.items():
  if auth.sha(checkout/name)!=want:raise ValueError('publication workflow changed '+name)
 remote=git('ls-remote','--heads','origin','refs/heads/main').split()[0];head=git('rev-parse','HEAD');prefix=dest(root)+stage+'/';allowed={prefix+n for n in payload}
 if head!=remote:
  git('fetch','--no-tags','origin','refs/heads/main')
  if git('merge-base',head,remote)==head:git('merge','--ff-only',remote)
  elif git('merge-base',head,remote)!=remote or not set(git('diff','--name-only',remote,head).splitlines())<=allowed:raise ValueError('remote divergence or unrelated pending commit')
 receipt=root/'publication/receipts'/f'{stage}.json'
 if receipt.exists():
  old=json.loads(receipt.read_text());commit=old.get('commit')
  if old.get('status')!='verified' or old.get('stage')!=stage or old.get('verified_files')!=len(payload) or git('merge-base',commit,remote)!=commit or set(git('ls-tree','-r','--name-only',commit,'--',prefix).splitlines())!=allowed:raise ValueError('existing publication receipt mismatch')
  for name,data in payload.items():
   blob=command(checkout,'git','show',commit+':'+prefix+name)
   if len(blob)!=len(data) or sha(blob)!=sha(data):raise ValueError('existing published blob mismatch')
  return old
 if git('diff','--cached','--name-only'):raise ValueError('unrelated staged work')
 for row in git('status','--porcelain','--untracked-files=all').splitlines():
  if row[3:] not in allowed:raise ValueError('unrelated checkout changes')
 for name,data in payload.items():
  p=checkout/(prefix+name)
  if p.is_symlink() or p.resolve()!=checkout.resolve()/(prefix+name):raise ValueError('unsafe export path')
  if p.exists() and p.read_bytes()!=data:raise ValueError('would overwrite existing export')
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
 args=('python3','thesis/publication/publish.py','--checkout',str(checkout),'--allowlist',str(root/'publication'/f'{stage}_allowlist.json'));command(checkout,*args,'--dry-run');out=json.loads(command(checkout,*args,'--message','Publish Gate MoE Phase 5C '+stage).decode());commit=out['commit']
 git('fetch','--no-tags','origin','refs/heads/main');remote=git('rev-parse','FETCH_HEAD')
 if out['status']=='unchanged':commit=git('log','-1','--format=%H','--',prefix)
 if git('ls-remote','--heads','origin','refs/heads/main').split()[0]!=remote or git('merge-base',commit,remote)!=commit or set(git('ls-tree','-r','--name-only',commit,'--',prefix).splitlines())!=allowed:raise ValueError('remote publication identity or inventory')
 if out['status']=='published' and not set(git('diff','--name-only',commit+'^',commit).splitlines())<=allowed:raise ValueError('unapproved publication changes')
 for name,data in payload.items():
  blob=command(checkout,'git','show',commit+':'+prefix+name)
  if len(blob)!=len(data) or sha(blob)!=sha(data):raise ValueError('remote export hash mismatch '+name)
 result={'status':'verified','stage':stage,'commit':commit,'parent':git('rev-parse',commit+'^'),'url':'https://github.com/vertico-defi/btc-regime-moe/commit/'+commit,'verified_files':len(payload),'utc_verified':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())};store5c.put_once(root/'publication/receipts'/f'{stage}.json',store5c.encode(result));return result
