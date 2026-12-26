"""Scoped immutable sanitized Phase 6A GitHub publication."""
import hashlib,json,os,re,subprocess,time
from pathlib import Path,PurePosixPath
import design6a,scope6a,store6a
ROOT=Path(__file__).resolve().parents[2];URL='https://github.com/vertico-defi/btc-regime-moe.git';STAGES=('implementation','pilot','final_results')
def sha(b):return hashlib.sha256(b).hexdigest()
def command(cwd,*args):
 p=subprocess.run(args,cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=420,env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GH_PROMPT_DISABLED':'1'})
 if p.returncode:
  lines=p.stderr.decode(errors='replace').strip().splitlines();reason=re.sub(r'https?://\S+','[remote]',lines[-1])[:220] if lines else 'exit '+str(p.returncode);raise RuntimeError(args[0]+' '+reason)
 return p.stdout
def safe(raw):
 text=raw.decode('utf-8').replace(str(ROOT),'<RUN>').replace(str(Path.home()),'<HOME>').replace('<PROJECT_ROOT>','<PROJECT_ROOT>').replace('<DOWNLOADS>','<DOWNLOADS>')
 if '\x00' in text or re.search(r'/ho' r'me/[^/\s]+|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}',text):raise ValueError('sensitive export text')
 return text.encode()
def prepare(stage):
 if not scope6a.fixture(ROOT) and (ROOT.parent!=Path.home()/'TradingUni/experiments' or not re.fullmatch(r'gate_hierarchical_moe_phase6a_[0-9]{8}T[0-9]{6}Z',ROOT.name) or (ROOT/'SYNTHETIC_ONLY').exists()):raise ValueError('invalid publication workspace')
 design=design6a.verify(ROOT)
 if stage not in STAGES:raise ValueError('publication stage')
 d=json.loads((ROOT/'DESIGN_FROZEN.json').read_text());payload={};sources={}
 def add(name,path):
  path=Path(path).absolute();n=PurePosixPath(name)
  if n.is_absolute() or '..' in n.parts or name in payload or path.is_symlink() or not path.is_file() or path.stat().st_size>5*1024*1024:raise ValueError('unsafe export '+name)
  raw=path.read_bytes();data=safe(raw);payload[name]=data;sources[name]={'source_sha256':sha(raw),'export_sha256':sha(data),'source_bytes':len(raw),'export_bytes':len(data),'sanitization':'none' if raw==data else 'private path redaction'}
 def aggregate(name,value,path):
  raw=Path(path).read_bytes();data=(json.dumps(value,sort_keys=True,allow_nan=False,indent=2)+'\n').encode();payload[name]=data;sources[name]={'source_sha256':sha(raw),'export_sha256':sha(data),'source_bytes':len(raw),'export_bytes':len(data),'sanitization':'aggregate-only projection'}
 for name in ('PROTOCOL.md','DESIGN_FROZEN.json','CODE_MANIFEST.json'):add(name,ROOT/name)
 for name,want in sorted(d['source_sha256'].items()):
  if sha((ROOT/name).read_bytes())!=want:raise ValueError('frozen export source changed')
  add(name,ROOT/name)
 if stage in ('pilot','final_results'):
  for name,status in (('pilot/INTEGRATED_VERIFIED.json',scope6a.status('pass_real_pilot_all_five_policies')),('pilot/RECOVERY_VERIFIED.json',scope6a.status('pass_real_fit_forecast_replay_recovery')),('pilot/STORAGE_BUDGET.json',scope6a.status('pass_measured_storage_budget'))):
   p=ROOT/name;v=json.loads(p.read_text())
   if v.get('status')!=status:raise ValueError('pilot publication prerequisite')
   keep={k:v[k] for k in ('status','days','scope','reference_F6_parent_prefix','recovered_matches_pilot','estimated_remaining_peak_bytes','protected_floor_bytes','shortfall_bytes') if k in v};aggregate(name,keep,p)
  add('CONFIG_FROZEN.json',ROOT/'CONFIG_FROZEN.json')
 if stage=='final_results':
  science=json.loads((ROOT/'SCIENCE_COMPLETE.json').read_text())
  if science.get('status')!=('pass_phase6a_synthetic_science' if scope6a.fixture(ROOT) else 'pass_phase6a_science'):raise ValueError('science publication prerequisite')
  for name in ('review/REPORT.md','review/CONTROL_SPEC.json','review/thesis/phase6a.tex','review/figure_sources/report6a.py','review/tables/intervals.json'):add(name,ROOT/name)
  for name in ('annual','linked'):
   p=ROOT/'review/tables'/f'{name}.json';rows=json.loads(p.read_text());groups={}
   for row in rows:groups.setdefault((row.get('year'),row['policy']),[]).append(row)
   output=[]
   for (year,policy),group in sorted(groups.items(),key=lambda x:(x[0][0] or 0,x[0][1])):
    if len(group)!=3:raise ValueError('seed aggregation inventory')
    row={'policy':policy,'seed_count':3}
    if year is not None:row['year']=year
    for metric in ('gross_return','sharpe','max_drawdown','turnover'):
     values=[x[metric] for x in group];row[metric]=sum(values)/3 if all(x is not None for x in values) else None
    output.append(row)
   aggregate('review/tables/'+name+'.json',output,p)
  p=ROOT/'review/tables/diagnostics.json';v=json.loads(p.read_text());out={'cells':len(v['cells']),'support_and_state':v['support_and_state'],'aggregate_head_neutralization':{}}
  for policy in ('G','GC','H','S','P'):
   out['aggregate_head_neutralization'][policy]=[{field:sum(cell['ablations'][policy]['neutral'][j][field] for cell in v['cells']) for field in ('origins','screened','scored_hits','entries_enabled','calls_vetoed','flips','unchanged','changed_when_original_available','available_origins')} for j in range(6)]
  aggregate('review/tables/diagnostics_aggregate.json',out,p)
 manifest={'stage':stage,'status':'synthetic_only' if scope6a.fixture(ROOT) else ('science_complete' if stage=='final_results' else 'incomplete'),'design_sha256':design,'files':sources,'excluded':['data','daily arrays','individual account records','trades','checkpoints','credentials','archives','PDFs','private logs'],'manifest_counted_separately':True};payload['EXPORT_MANIFEST.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode();snapshot=ROOT/'publication/snapshots'/stage
 for name,data in sorted(payload.items()):store6a.put_once(snapshot/name,data)
 if {p.relative_to(snapshot).as_posix() for p in snapshot.rglob('*') if p.is_file()}!=set(payload):raise ValueError('immutable export inventory')
 prefix=('synthetic/phase6a_rehearsal/'+ROOT.name+'/' if scope6a.fixture(ROOT) else 'thesis/gate_hierarchical_moe/phase6a/'+ROOT.name+'/')+stage+'/';store6a.put_once(ROOT/'publication'/f'{stage}_allowlist.json',store6a.encode([prefix+n for n in sorted(payload)]));return payload

def fixture_git(stage,payload):
 base=ROOT/'publication/local_git';base.mkdir(mode=0o700,parents=True,exist_ok=True);work=base/'work';bare=base/'origin.git'
 prefix=['bwrap','--unshare-all','--die-with-parent','--ro-bind','/usr','/usr','--ro-bind','/bin','/bin','--ro-bind','/lib','/lib','--ro-bind','/lib64','/lib64','--ro-bind','/etc','/etc','--bind',str(base),'/fixture','--tmpfs','/tmp','--proc','/proc','--dev','/dev','--chdir','/fixture','--setenv','HOME','/tmp','--setenv','PATH','/usr/bin:/bin','--setenv','GIT_CONFIG_NOSYSTEM','1','--setenv','GIT_CONFIG_GLOBAL','/dev/null','--','git']
 def git(*args):return command(ROOT,*prefix,*args)
 if not bare.exists():
  git('init','--bare','/fixture/origin.git');git('init','-b','main','/fixture/work');git('-C','/fixture/work','config','user.name','Synthetic Fixture');git('-C','/fixture/work','config','user.email','fixture@example.invalid');git('-C','/fixture/work','remote','add','origin','/fixture/origin.git')
 prefix_path='synthetic/phase6a_rehearsal/'+ROOT.name+'/'+stage+'/';receipt=ROOT/'publication/receipts'/f'{stage}.json'
 if receipt.exists():
  old=json.loads(receipt.read_text());commit=old.get('commit')
  if old.get('status')!='verified_synthetic_local_git' or old.get('verified_files')!=len(payload):raise ValueError('synthetic publication receipt')
  for name,data in payload.items():
   blob=git('-C','/fixture/work','show',commit+':'+prefix_path+name)
   if len(blob)!=len(data) or sha(blob)!=sha(data):raise ValueError('synthetic remote blob mismatch')
  return old
 for name,data in payload.items():
  path=work/(prefix_path+name);path.parent.mkdir(parents=True,exist_ok=True);store6a.put_once(path,data)
 git('-C','/fixture/work','add','--',prefix_path);git('-C','/fixture/work','commit','-m','Synthetic fixture '+stage);git('-C','/fixture/work','push','origin','main');git('-C','/fixture/work','fetch','origin','refs/heads/main');commit=git('-C','/fixture/work','rev-parse','FETCH_HEAD').decode().strip()
 for name,data in payload.items():
  blob=git('-C','/fixture/work','show',commit+':'+prefix_path+name)
  if len(blob)!=len(data) or sha(blob)!=sha(data):raise ValueError('synthetic remote blob mismatch')
 return {'status':'verified_synthetic_local_git','stage':stage,'commit':commit,'verified_files':len(payload),'network_isolation':'bwrap-unshare-all','scope':'synthetic_only'}

def publish(stage,guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 payload=prepare(stage)
 if scope6a.fixture(ROOT):
  result=fixture_git(stage,payload);store6a.put_once(ROOT/'publication/receipts'/f'{stage}.json',store6a.encode(result));return result
 base=Path('/tmp')/('phase6a-publication-'+ROOT.name.rsplit('_',1)[-1]);checkout=base/'checkout'
 if not base.exists():base.mkdir(mode=0o700)
 if base.is_symlink() or base.stat().st_uid!=os.getuid() or base.stat().st_mode&0o077:raise ValueError('private checkout unavailable')
 if not checkout.exists():command(base,'git','clone','--quiet','--single-branch','--branch','main','--filter=blob:none','--sparse',URL,'checkout');command(checkout,'git','sparse-checkout','set','thesis/publication','thesis/gate_hierarchical_moe/phase6a')
 def git(*args):return command(checkout,'git',*args).decode().strip()
 if git('remote','get-url','origin')!=URL or git('remote','get-url','--push','origin')!=URL or git('branch','--show-current')!='main':raise ValueError('unexpected remote')
 for name,want in {'AGENTS.md':'629ec6a84cfeb46855dc436d93ba42625a868bf75d0c7d578fed4cb94793382b','thesis/publication/README.md':'b5fef9ee51cf60e3ab9ab60893cf6f5f47b104a5c8eb56a50c776f4ec4a9481b','thesis/publication/publish.py':'0015461f94d4a4c9081619269b78be1ee71e10684bb5c62da508dd1bbf48df87'}.items():
  if sha((checkout/name).read_bytes())!=want:raise ValueError('publication workflow changed '+name)
 remote=git('ls-remote','--heads','origin','refs/heads/main').split()[0];head=git('rev-parse','HEAD');prefix='thesis/gate_hierarchical_moe/phase6a/'+ROOT.name+'/'+stage+'/';allowed={prefix+n for n in payload}
 if head!=remote:
  git('fetch','--no-tags','origin','refs/heads/main')
  if git('merge-base',head,remote)==head:git('merge','--ff-only',remote)
  elif git('merge-base',head,remote)!=remote or not set(git('diff','--name-only',remote,head).splitlines())<=allowed:raise ValueError('remote divergence')
 receipt=ROOT/'publication/receipts'/f'{stage}.json'
 if receipt.exists():
  old=json.loads(receipt.read_text());commit=old['commit']
  if old.get('status')!='verified' or old.get('verified_files')!=len(payload) or git('merge-base',commit,remote)!=commit or set(git('ls-tree','-r','--name-only',commit,'--',prefix).splitlines())!=allowed:raise ValueError('publication receipt mismatch')
  for name,data in payload.items():
   blob=command(checkout,'git','show',commit+':'+prefix+name)
   if len(blob)!=len(data) or sha(blob)!=sha(data):raise ValueError('published blob mismatch')
  return old
 if git('diff','--cached','--name-only'):raise ValueError('unrelated staged work')
 for row in git('status','--porcelain','--untracked-files=all').splitlines():
  if row[3:] not in allowed:raise ValueError('unrelated checkout changes')
 for name,data in payload.items():
  p=checkout/(prefix+name)
  if p.is_symlink() or p.resolve()!=checkout.resolve()/(prefix+name) or (p.exists() and p.read_bytes()!=data):raise ValueError('unsafe export path')
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
 args=(str(Path(os.sys.executable)),'-I','-B','thesis/publication/publish.py','--checkout',str(checkout),'--allowlist',str(ROOT/'publication'/f'{stage}_allowlist.json'));command(checkout,*args,'--dry-run');out=json.loads(command(checkout,*args,'--message','Publish Gate MoE Phase 6A '+stage));commit=out['commit'];git('fetch','--no-tags','origin','refs/heads/main');remote=git('rev-parse','FETCH_HEAD')
 if out['status']=='unchanged':commit=git('log','-1','--format=%H','--',prefix)
 if git('ls-remote','--heads','origin','refs/heads/main').split()[0]!=remote or git('merge-base',commit,remote)!=commit or set(git('ls-tree','-r','--name-only',commit,'--',prefix).splitlines())!=allowed:raise ValueError('remote identity or inventory')
 if out['status']=='published' and not set(git('diff','--name-only',commit+'^',commit).splitlines())<=allowed:raise ValueError('unapproved publication changes')
 for name,data in payload.items():
  blob=command(checkout,'git','show',commit+':'+prefix+name)
  if len(blob)!=len(data) or sha(blob)!=sha(data):raise ValueError('remote export hash mismatch '+name)
 result={'status':'verified','stage':stage,'commit':commit,'parent':git('rev-parse',commit+'^'),'url':'https://github.com/vertico-defi/btc-regime-moe/commit/'+commit,'verified_files':len(payload),'utc_verified':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())};store6a.put_once(receipt,store6a.encode(result));return result
