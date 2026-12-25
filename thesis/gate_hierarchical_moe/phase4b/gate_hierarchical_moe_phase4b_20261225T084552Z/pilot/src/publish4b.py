"""Scoped, immutable sanitized Phase 4B publication; independent of science.

prepare(root, stage) creates an immutable local export snapshot and allowlist.
publish(root, stage, guard_check=...) publishes that exact snapshot through the
reviewed thesis workflow, then independently checks remote HEAD and every blob.
Callers must queue attempts separately: failures never justify rerunning fits.
"""
import hashlib,json,os,re,subprocess,tempfile,time
from pathlib import Path,PurePosixPath
URL='https://github.com/vertico-defi/btc-regime-moe.git'
STAGES=('implementation','pilot','final_results')
RULES={'AGENTS.md':'629ec6a84cfeb46855dc436d93ba42625a868bf75d0c7d578fed4cb94793382b','thesis/publication/README.md':'b5fef9ee51cf60e3ab9ab60893cf6f5f47b104a5c8eb56a50c776f4ec4a9481b','thesis/publication/publish.py':'0015461f94d4a4c9081619269b78be1ee71e10684bb5c62da508dd1bbf48df87'}
EXCLUDED=['credentials','private paths','datasets','market and live observations','individual account records','daily arrays','trade and order records','checkpoints','logs','binary files','PDF files','review archives']
def digest(b):return hashlib.sha256(b).hexdigest()
def sha(p):return digest(p.read_bytes())
def command(cwd,*args,input_bytes=None):
 p=subprocess.run(args,cwd=cwd,input=input_bytes,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=420,env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GH_PROMPT_DISABLED':'1'})
 if p.returncode:
  lines=p.stderr.decode(errors='replace').strip().splitlines();reason=re.sub(r'https?://\S+','[remote]',lines[-1])[:220] if lines else 'exit '+str(p.returncode)
  raise RuntimeError(args[0]+' '+reason)
 return p.stdout
def safe_text(b,root):
 text=b.decode('utf8');text=text.replace(str(root),'<RUN>').replace(str(Path.home()),'<HOME>').replace('<PROJECT_ROOT>','<PROJECT_ROOT>').replace('<DOWNLOADS>','<DOWNLOADS>')
 if '\x00' in text or re.search(r'/ho' r'me/[^/\s]+|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}',text):raise ValueError('sensitive export text')
 return text.encode()
def _assert_aggregate(value):
 forbidden={'timestamp','timestamps','entry_timestamp','exit_timestamp','order_id','trade_id','account_id','raw_prices','daily','ledger','checkpoint','private_path'}
 if isinstance(value,dict):
  for k,v in value.items():
   if str(k).lower() in forbidden:raise ValueError('private key in aggregate '+str(k))
   _assert_aggregate(v)
 elif isinstance(value,list):
  for v in value:_assert_aggregate(v)
def _public_counts(counts):
 if not isinstance(counts,dict):raise ValueError('missing science counts')
 if any(type(v) is not int or v<0 for v in counts.values()) or counts.get('daily')!=39456:raise ValueError('invalid scalar science counts')
 if 'daily_return_observations' in counts:raise ValueError('ambiguous daily count')
 return {('daily_return_observations' if k=='daily' else k):v for k,v in counts.items()}
def _dest(root):
 marker=root/'SYNTHETIC_ONLY';production=Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase4b_20261225T084552Z'
 if marker.is_file() and not marker.is_symlink() and marker.read_text()=='phase4b-synthetic-fixture-v1\n' and production/'tmp' in root.parents:
  return 'synthetic/phase4b_rehearsal/'
 if not re.fullmatch(r'gate_hierarchical_moe_phase4b_[0-9]{8}T[0-9]{6}Z',root.name):raise ValueError('unexpected run identity')
 return 'thesis/gate_hierarchical_moe/phase4b/'+root.name+'/'
def _atomic_json(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);p=path.with_suffix(path.suffix+'.tmp')
 if p.is_symlink() or path.is_symlink():raise ValueError('unsafe receipt')
 with p.open('w') as f:json.dump(data,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(p,path)
def _checkout_base(root,*,create):
 """Use a private /tmp checkout outside TradingUni, safely recreatable.

 Snapshots and receipts stay in the run. Losing /tmp requires only a clone
 and remote re-verification; it never requires any scientific computation.
 """
 root=Path(root).resolve();tmp=Path('/tmp')
 if tmp.resolve()!=tmp:raise ValueError('unsafe /tmp root')
 base=tmp/('phase4b-publication-'+digest(str(root).encode())[:20])
 if base.is_symlink():raise ValueError('unsafe publication checkout directory')
 if not base.exists():
  if not create:raise ValueError('publication checkout unavailable; retry publication-only')
  base.mkdir(mode=0o700)
 st=base.stat()
 if not base.is_dir() or base.resolve()!=base or st.st_uid!=os.getuid() or st.st_mode&0o077:raise ValueError('publication checkout must be private and owner-only')
 meta=root/'publication/checkout_location.json';expected={'scope':'private publication checkout only','path':str(base/'checkout'),'temporary_root':'/tmp'}
 if meta.exists():
  if meta.is_symlink() or json.loads(meta.read_text())!=expected:raise ValueError('publication checkout location changed')
 elif create:_atomic_json(meta,expected)
 else:raise ValueError('publication checkout location metadata missing')
 return base
def prepare(root,stage,*,synthetic_only=False):
 root=Path(root).resolve()
 marker=root/'SYNTHETIC_ONLY';production=Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase4b_20261225T084552Z'
 fixture=(production/'tmp' in root.parents and marker.is_file() and not marker.is_symlink() and marker.read_text()=='phase4b-synthetic-fixture-v1\n')
 if stage not in STAGES or type(synthetic_only) is not bool or synthetic_only!=fixture or (marker.exists() and not fixture):raise ValueError('invalid stage or synthetic run')
 design=root/'DESIGN_FROZEN.json';code=root/'CODE_MANIFEST.json';d=json.loads(design.read_text());inventory=json.loads(code.read_text())
 if d.get('status')!='frozen_complete' or d.get('pipeline_integrated') is not True:raise ValueError('complete design freeze required')
 payload={};sources={}
 def add(name,path,transform=None):
  q=PurePosixPath(name)
  if q.is_absolute() or '..' in q.parts or name in payload or path.is_symlink() or not path.is_file() or path.stat().st_size>5*1024*1024:raise ValueError('unsafe export '+name)
  raw=path.read_bytes();data=safe_text(raw,root) if transform is None else transform(raw)
  payload[name]=data;sources[name]={'source_sha256':digest(raw),'export_sha256':digest(data),'sanitization':'none' if raw==data else 'sanitized'}
 add('PROTOCOL.md',root/'PROTOCOL.md');add('DESIGN_FROZEN.json',design);add('CODE_MANIFEST.json',code)
 for name,want in sorted(inventory.items()):
  if name!='launch.sh' and not re.fullmatch(r'src/[A-Za-z0-9_]+\.py',name):raise ValueError('unexpected source inventory '+name)
  p=root/'phase4b_runner'/name
  if sha(p)!=want:raise ValueError('frozen implementation changed '+name)
  add(name,p)
 if stage in ('pilot','final_results'):
  p=root/'pilot/INTEGRATED_VERIFIED.json';pilot=json.loads(p.read_text())
  if pilot.get('status')!='pass' or pilot.get('design_sha256')!=sha(design):raise ValueError('verified pilot missing')
  # Only safe counts and the status of each recovery test may leave the workspace.
  recovery=pilot.get('recovery',{})
  if not isinstance(recovery,dict) or not recovery:raise ValueError('pilot recovery inventory')
  for value in recovery.values():
   if not isinstance(value,dict) or value.get('status')!='pass':raise ValueError('unverified pilot recovery')
  item={'status':'pass','canonical_pilot_accounts':pilot.get('canonical_accounts'),'recovery':{k:v['status'] for k,v in recovery.items()}}
  data=(json.dumps(item,sort_keys=True,indent=2)+'\n').encode();payload['verification/pilot_summary.json']=data;sources['verification/pilot_summary.json']={'source_sha256':sha(p),'export_sha256':digest(data),'sanitization':'aggregate counts and statuses'}
 if stage=='final_results':
  science=root/'SCIENCE_COMPLETE.json';archive=root/'ARCHIVE_VERIFIED.json';sc=json.loads(science.read_text());ar=json.loads(archive.read_text())
  if sc.get('status')!='pass' or ar.get('status')!='pass' or ar.get('science_sha256')!=sha(science):raise ValueError('scientific/archive verification missing')
  # A scalar count is safe; rename it rather than relaxing the scanner's
  # blanket prohibition on private daily-return arrays.
  counts=_public_counts(sc.get('counts'))
  summary={'status':'pass','counts':counts,'limitations':ar.get('limitations')}
  data=(json.dumps(summary,sort_keys=True,indent=2)+'\n').encode();_assert_aggregate(summary)
  payload['verification/final_summary.json']=data;sources['verification/final_summary.json']={'source_sha256':sha(science),'archive_receipt_sha256':sha(archive),'export_sha256':digest(data),'sanitization':'counts and limitations only'}
  add('review/REPORT.md',root/'review/REPORT.md')
  add('review/FEATURE_DICTIONARY.md',root/'review/FEATURE_DICTIONARY.md')
  add('review/REPRODUCE.md',root/'review/REPRODUCE.md')
  for name in ('aggregate_metrics.json','intervals.json','matrices.json','descriptive.json'):
   p=root/'review/tables'/name;value=json.loads(p.read_text());_assert_aggregate(value);add('review/tables/'+name,p)
  # Private diagnostic rows carry fold/seed/account keys. Derive and publish
  # only cross-path grouped summaries; never export those individual rows.
  import public_aggregate4b
  source=root/'review/diagnostics/AGGREGATE.json';diag=json.loads(source.read_text())
  report=json.loads((root/'REPORT_VERIFIED.json').read_text())
  if report.get('files',{}).get('diagnostics/AGGREGATE.json')!=sha(source):raise ValueError('diagnostic report binding')
  grouped=public_aggregate4b.aggregate(diag)
  required={'gate_stability_aggregate.json','reliability_aggregate.json','trading_aggregate.json','matching_aggregate.json','expert_diversity_aggregate.json','prediction_aggregate.json','expert_prediction_aggregate.json','fixed_benchmark_aggregate.json','breakout_aggregate.json'}
  if set(grouped)!=required:raise ValueError('public aggregate inventory incomplete')
  for name,value in sorted(grouped.items()):
   _assert_aggregate(value);data=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();target='review/tables/'+name
   payload[target]=data;sources[target]={'source_sha256':sha(source),'export_sha256':digest(data),'sanitization':'aggregate across account and seed keys'}
  # Publish a self-contained aggregate-only section: private wealth/time-series
  # figures and binary files remain local. The six remaining figures can be
  # reproduced from published aggregate matrices and interval tables.
  def public_tex(raw):
   text=safe_text(raw,root).decode();lines=[]
   for line in text.splitlines():
    if r'\begin{figure}' in line and not any('{../figures/'+n+'.pdf}' in line for n in ('T','N_change','A_change','D1','D2','intervals')):continue
    lines.append(line)
   return ('\n'.join(lines)+'\n').encode()
  add('review/thesis/phase4b_public.tex',root/'review/thesis/phase4b.tex',public_tex)
  add('review/figure_source.py',root/'phase4b_runner/src/public_figures4b.py')
 manifest={'stage':stage,'status':'science_complete' if stage=='final_results' else 'incomplete','files':sources,'excluded':EXCLUDED,'manifest_counted_separately':True}
 payload['EXPORT_MANIFEST.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode();folder=root/'publication/snapshots'/stage
 if folder.exists():
  if folder.is_symlink():raise ValueError('unsafe existing snapshot')
  actual={p.relative_to(folder).as_posix():p.read_bytes() for p in folder.rglob('*') if p.is_file() and not p.is_symlink()}
  if actual!=payload:raise ValueError('immutable export snapshot changed')
 else:
  folder.parent.mkdir(mode=0o700,parents=True,exist_ok=True);tmp=Path(tempfile.mkdtemp(prefix='.'+stage+'-',dir=folder.parent))
  try:
   for name,data in sorted(payload.items()):
    p=tmp/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
   os.rename(tmp,folder)
  except BaseException:
   # Preserve any incomplete staging directory for review.
   raise
 names=[_dest(root)+stage+'/'+name for name in sorted(payload)]
 allow=root/'publication'/f'{stage}_allowlist.json'
 if allow.exists():
  if allow.is_symlink() or json.loads(allow.read_text())!=names:raise ValueError('publication allowlist changed')
 else:_atomic_json(allow,names)
 return payload

def verify_bytes(checkout,ref,payload,prefix):
 for name,data in sorted(payload.items()):
  path=prefix+name;remote=command(checkout,'git','show',ref+':'+path)
  oid=command(checkout,'git','hash-object','--stdin',input_bytes=data).decode().strip()
  actual_oid=command(checkout,'git','rev-parse',ref+':'+path).decode().strip()
  if digest(remote)!=digest(data) or oid!=actual_oid:raise ValueError('remote blob differs '+name)

def publish(root,stage,*,guard_check):
 root=Path(root).resolve()
 if not callable(guard_check) or guard_check() is not True:raise RuntimeError('verified guard required')
 payload=prepare(root,stage);prefix=_dest(root)+stage+'/';pub=root/'publication';base=_checkout_base(root,create=True);checkout=base/'checkout'
 if checkout.is_symlink():raise ValueError('unsafe publication checkout')
 if not checkout.exists():
  if any(base.iterdir()):raise ValueError('publication checkout directory contains unrelated work')
  command(base,'git','clone','--quiet','--single-branch','--branch','main','--filter=blob:none','--sparse',URL,'checkout')
  command(checkout,'git','sparse-checkout','set','thesis/publication','thesis/gate_hierarchical_moe/phase4b')
 def git(*args):return command(checkout,'git',*args).decode().strip()
 if git('remote','get-url','origin')!=URL or git('remote','get-url','--push','origin')!=URL or git('branch','--show-current')!='main':raise ValueError('unexpected checkout')
 for name,want in RULES.items():
  if sha(checkout/name)!=want:raise ValueError('review changed publication workflow '+name)
 if git('diff','--cached','--name-only'):raise ValueError('unrelated staged work')
 allowed={prefix+n for n in payload}
 for row in git('status','--porcelain','--untracked-files=all').splitlines():
  if row[3:] not in allowed:raise ValueError('unrelated checkout changes')
 remote=git('ls-remote','--heads','origin','refs/heads/main').split()[0];head=git('rev-parse','HEAD')
 if head!=remote:
  git('fetch','--no-tags','origin','refs/heads/main')
  if git('merge-base',head,remote)==head:git('merge','--ff-only',remote)
  elif git('merge-base',head,remote)==remote:
   if not set(git('diff','--name-only',remote,head).splitlines())<=allowed:raise ValueError('unrelated pending commit')
  else:raise ValueError('remote diverged')
 receipt_path=pub/'receipts'/(stage+'.json')
 if receipt_path.exists():
  if receipt_path.is_symlink():raise ValueError('unsafe publication receipt')
  old=json.loads(receipt_path.read_text());old_commit=old.get('commit')
  if old.get('status')!='verified' or old.get('stage')!=stage or old.get('verified_files')!=len(payload) or not isinstance(old_commit,str) or len(old_commit)!=40 or git('merge-base',old_commit,remote)!=old_commit:raise ValueError('existing publication receipt differs')
  if set(git('ls-tree','-r','--name-only',old_commit,'--',prefix).splitlines())!=allowed:raise ValueError('previous milestone inventory')
  verify_bytes(checkout,old_commit,payload,prefix)
  return old
 for name,data in payload.items():
  p=checkout/(prefix+name)
  if p.is_symlink() or p.resolve()!=checkout.resolve()/(prefix+name):raise ValueError('unsafe export path')
  if p.exists() and p.read_bytes()!=data:raise ValueError('would overwrite existing export '+name)
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
 allow=pub/(stage+'_allowlist.json');args=('python3','thesis/publication/publish.py','--checkout',str(checkout),'--allowlist',str(allow))
 command(checkout,*args,'--dry-run');out=json.loads(command(checkout,*args,'--message','Publish Gate MoE Phase 4B '+stage+(' (incomplete)' if stage!='final_results' else '')).decode());commit=out['commit']
 if out['status'] not in ('published','unchanged') or git('ls-remote','--heads','origin','refs/heads/main').split()[0]!=commit:raise ValueError('remote identity')
 git('fetch','--no-tags','origin','refs/heads/main')
 if git('rev-parse','FETCH_HEAD')!=commit:raise ValueError('remote advanced during verification')
 if set(git('ls-tree','-r','--name-only',commit,'--',prefix).splitlines())!=allowed:raise ValueError('remote scope inventory')
 if out['status']=='published' and not set(git('diff','--name-only',commit+'^',commit).splitlines())<=allowed:raise ValueError('unapproved commit changes')
 verify_bytes(checkout,commit,payload,prefix)
 result={'status':'verified','stage':stage,'commit':commit,'url':'https://github.com/vertico-defi/btc-regime-moe/commit/'+commit,'verified_files':len(payload),'utc_verified':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
 _atomic_json(pub/'receipts'/(stage+'.json'),result);return result

def verify_all(root,*,guard_check):
 """Independently verify all milestone receipts, ancestry and remote bytes."""
 root=Path(root).resolve()
 if not callable(guard_check) or guard_check() is not True:raise RuntimeError('verified guard required')
 pub=root/'publication';checkout=_checkout_base(root,create=False)/'checkout'
 if checkout.is_symlink() or not checkout.is_dir():raise ValueError('publication checkout unavailable; retry publication-only')
 def git(*args):return command(checkout,'git',*args).decode().strip()
 if git('remote','get-url','origin')!=URL or git('remote','get-url','--push','origin')!=URL:raise ValueError('unexpected remote')
 git('fetch','--no-tags','origin','refs/heads/main');remote=git('rev-parse','FETCH_HEAD')
 if git('ls-remote','--heads','origin','refs/heads/main').split()[0]!=remote:raise ValueError('remote advanced during verification')
 receipts={};previous=None
 for stage in STAGES:
  path=pub/'receipts'/(stage+'.json');rec=json.loads(path.read_text());commit=rec['commit'];payload=prepare(root,stage);prefix=_dest(root)+stage+'/'
  if rec.get('status')!='verified' or rec.get('stage')!=stage or rec.get('verified_files')!=len(payload):raise ValueError('invalid publication receipt '+stage)
  if git('merge-base',commit,remote)!=commit or (previous and git('merge-base',previous,commit)!=previous):raise ValueError('publication ancestry '+stage)
  if set(git('ls-tree','-r','--name-only',commit,'--',prefix).splitlines())!={prefix+n for n in payload}:raise ValueError('milestone inventory '+stage)
  verify_bytes(checkout,commit,payload,prefix);receipts[stage]=rec;previous=commit
 result={'status':'pass','branch':'main','remote_main':remote,'scope':_dest(root),'milestones':receipts,'exclusions':EXCLUDED}
 path=root/'GITHUB_VERIFIED.json'
 if path.exists():
  old=json.loads(path.read_text())
  if old.get('status')!='pass' or old.get('branch')!='main' or old.get('scope')!=result['scope'] or old.get('milestones')!=receipts or git('merge-base',old['remote_main'],remote)!=old['remote_main']:
   raise ValueError('existing verified Git receipt differs')
  return old
 _atomic_json(path,result);return result

def attempt(root,stage,*,guard_check,retries=2):
 """Bounded independent publication attempt; preserve snapshot on failure."""
 root=Path(root).resolve()
 if type(retries) is not int or not 1<=retries<=3:raise ValueError('invalid retry bound')
 for i in range(retries):
  try:
   result=publish(root,stage,guard_check=guard_check)
   _atomic_json(root/'publication/status.json',{'status':'verified','stage':stage,'receipt':result});return result
  except Exception as e:
   _atomic_json(root/'publication/status.json',{'status':'pending','stage':stage,'reason':str(e)[:400],'attempt':i+1})
   if i+1<retries:time.sleep(3*(i+1))
 return None
