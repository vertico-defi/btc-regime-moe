"""Scoped, immutable sanitized Phase 5B publication; independent of science."""
import hashlib,json,os,re,subprocess,tempfile,time
from pathlib import Path,PurePosixPath
URL='https://github.com/vertico-defi/btc-regime-moe.git';STAGES=('implementation','pilot','final_results')
RULES={'AGENTS.md':'629ec6a84cfeb46855dc436d93ba42625a868bf75d0c7d578fed4cb94793382b','thesis/publication/README.md':'b5fef9ee51cf60e3ab9ab60893cf6f5f47b104a5c8eb56a50c776f4ec4a9481b','thesis/publication/publish.py':'0015461f94d4a4c9081619269b78be1ee71e10684bb5c62da508dd1bbf48df87'}
EXCLUDED=['credentials','private paths','datasets','market and live observations','individual account records','daily arrays','trade and order records','checkpoints','logs','binary files','PDF files','review archives']
def digest(b):return hashlib.sha256(b).hexdigest()
def sha(p):return digest(Path(p).read_bytes())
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
def assert_aggregate(value):
 forbidden={'timestamp','timestamps','entry_timestamp','exit_timestamp','order_id','trade_id','account_id','raw_prices','daily','ledger','checkpoint','private_path'}
 if isinstance(value,dict):
  for k,v in value.items():
   if str(k).lower() in forbidden:raise ValueError('private key in aggregate '+str(k))
   assert_aggregate(v)
 elif isinstance(value,list):
  for v in value:assert_aggregate(v)
def _dest(root):
 import receipt5b
 if receipt5b._scope(root)=='synthetic':return 'synthetic/phase5b_rehearsal/'+root.name+'/'
 if not re.fullmatch(r'gate_hierarchical_moe_phase5b_[0-9]{8}T[0-9]{6}Z',root.name) or (root/'SYNTHETIC_ONLY').exists():raise ValueError('unexpected production run identity')
 return 'thesis/gate_hierarchical_moe/phase5b/'+root.name+'/'
def _atomic_json(path,data):
 path.parent.mkdir(parents=True,exist_ok=True);p=path.with_suffix(path.suffix+'.tmp')
 if p.is_symlink() or path.is_symlink():raise ValueError('unsafe publication receipt')
 with p.open('w') as f:json.dump(data,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(p,path)
def _checkout_base(root,create):
 root=Path(root).resolve();tmp=Path('/tmp');base=tmp/('phase5b-publication-'+digest(str(root).encode())[:20])
 if tmp.resolve()!=tmp or base.is_symlink():raise ValueError('unsafe publication checkout directory')
 if not base.exists():
  if not create:raise ValueError('publication checkout unavailable')
  base.mkdir(mode=0o700)
 st=base.stat()
 if not base.is_dir() or base.resolve()!=base or st.st_uid!=os.getuid() or st.st_mode&0o077:raise ValueError('publication checkout must be private')
 meta=root/'publication/checkout_location.json';expected={'scope':'private publication checkout only','path':str(base/'checkout'),'temporary_root':'/tmp'}
 if meta.exists():
  if meta.is_symlink() or json.loads(meta.read_text())!=expected:raise ValueError('publication checkout location changed')
 elif create:_atomic_json(meta,expected)
 else:raise ValueError('publication checkout metadata missing')
 return base
def _aggregate(diag):
 cells=diag['cells']
 if len(cells)!=9:raise ValueError('diagnostic inventory')
 folds=[]
 for fold in (1,2,3):
  rows=[v for v in cells if v['fold']==fold]
  if len(rows)!=3:raise ValueError('diagnostic fold inventory')
  policy={}
  for name in rows[0]['trade_summary']:
   fields=('eligible_count','long_calls','short_calls','neutral_calls','submitted','fills','cancelled','blocked_nonzero_calls','long_position_observations','short_position_observations','flat_position_observations','holding_ms_sum')
   policy[name]={k:sum(r['trade_summary'][name][k] for r in rows) for k in fields}
   policy[name]['exit_counts']={reason:sum(r['trade_summary'][name]['exit_counts'][reason] for r in rows) for reason in ('hit','timeout','gap')}
  match={}
  for name in rows[0]['matched_pairs']:
   fields=('left_fills','right_fills','common_same_side','simultaneous_opposite','left_only','right_only','left_only_same_call_other_occupied','right_only_same_call_other_occupied')
   match[name]={k:sum(r['matched_pairs'][name][k] for r in rows) for k in fields}
  reach={}
  for name in ('old_B1','old_B3','new_price4','new_six'):
   reach[name]={k:sum(r['reachability'][name][k] for r in rows) for k in ('eligible','p20','reachable','both_directions','threshold_only')}
  support={}
  for window in ('short','broad'):
   a=[r['window_coverage'][window]['new']['observed_hits'] for r in rows];n=sum(v['rows'] for v in a);support[window]={'observed_hits':n,'covered_posterior_share':sum(v['rows']*v['selection_mass_share'] for v in a if v['selection_mass_share'] is not None)/n if n else None,'highest_volatility_supported_cells':sum(r['highest_volatility']['state'] in r['window_coverage'][window]['new']['supported_states'] for r in rows)}
  pairs=[]
  for i in range(1,7):
   for j in range(i+1,7):
    values=[next(x for x in r['pairs']['own_p20_hits']['pairs'] if (x['expert_i'],x['expert_j'])==(i,j)) for r in rows];total=sum(x['rows'] for x in values);pairs.append({'expert_i':i,'expert_j':j,'rows':total,'both_active':sum(x['both_active'] for x in values),'both_neutral':sum(x['both_neutral'] for x in values),'simultaneous_errors':sum(x['simultaneous_errors'] for x in values),'action_disagreement':sum(x['rows']*x['action_disagreement'] for x in values if x['action_disagreement'] is not None)/total if total else None})
  folds.append({'fold':fold,'seed_count':3,'trade_summary':policy,'matched_pairs':match,'reachability':reach,'support':support,'expert_pairs':pairs})
 value={'scope':'fold-level aggregates across three shared-date seeds; counts are not independent events','folds':folds,'positive_controls':diag['positive_controls'],'limits':diag['limits']};assert_aggregate(value);return value
def prepare(root,stage):
 root=Path(root).resolve(strict=True);_dest(root)
 if stage not in STAGES:raise ValueError('invalid publication stage')
 design=root/'DESIGN_FROZEN.json';code=root/'CODE_MANIFEST.json';d=json.loads(design.read_text());inventory=json.loads(code.read_text())
 if d.get('status')!='frozen_complete' or d.get('pipeline_integrated') is not True or d.get('source_sha256')!=inventory:raise ValueError('complete design freeze required')
 payload={};sources={}
 def add(name,path):
  q=PurePosixPath(name)
  if q.is_absolute() or '..' in q.parts or q.as_posix()!=name or name in payload or path.is_symlink() or not path.is_file() or path.stat().st_size>5*1024*1024:raise ValueError('unsafe export '+name)
  raw=path.read_bytes();data=safe_text(raw,root);payload[name]=data;sources[name]={'source_sha256':digest(raw),'export_sha256':digest(data),'source_bytes':len(raw),'export_bytes':len(data),'sanitization':'none' if raw==data else 'private path redaction'}
 def aggregate(name,value,source):
  assert_aggregate(value);data=(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode();payload[name]=data;sources[name]={'source_sha256':sha(source),'export_sha256':digest(data),'source_bytes':source.stat().st_size,'export_bytes':len(data),'sanitization':'aggregate-only projection'}
 for name in ('PROTOCOL.md','DESIGN_FROZEN.json','CODE_MANIFEST.json'):add(name,root/name)
 for name,want in sorted(inventory.items()):
  if name!='launch.sh' and not re.fullmatch(r'src/[A-Za-z0-9_]+\.(?:py|c)',name):raise ValueError('unexpected source inventory '+name)
  path=root/'phase5b_runner'/name
  if sha(path)!=want:raise ValueError('frozen implementation changed '+name)
  add(name,path)
 if stage in ('pilot','final_results'):
  p=root/'pilot/INTEGRATED_VERIFIED.json';r=root/'pilot/RECOVERY_VERIFIED.json';pilot=json.loads(p.read_text());recovery=json.loads(r.read_text())
  if pilot.get('status')!='pass_real_integrated_pilot' or pilot.get('design_sha256')!=sha(design) or pilot.get('policy_count')!=14 or recovery.get('status')!='pass_real_recovery' or set(recovery.get('operations',{}))!={'expert','allocation','replay'}:raise ValueError('verified pilot or recovery missing')
  aggregate('verification/pilot_summary.json',{'status':'verified_incomplete_experiment','policies':14,'pilot_days':pilot['days'],'interruption_recovery':{k:v['matches_pilot'] for k,v in recovery['operations'].items()},'corruption_rejected':recovery['corrupted_commit_rejected']},p)
 if stage=='final_results':
  science=root/'SCIENCE_COMPLETE.json';archive=root/'ARCHIVE_VERIFIED.json';sc=json.loads(science.read_text());ar=json.loads(archive.read_text())
  if sc.get('status')!='pass_scientific_completion' or ar.get('status')!='pass_independent_archive_verification' or ar.get('design_sha256')!=sha(design):raise ValueError('scientific/archive verification missing')
  aggregate('verification/final_summary.json',{'status':'scientific_and_archive_verified','counts':sc['counts'],'archive_verification':'independent, isolated','limitations':ar['independent']['limits']},science)
  add('review/REPORT.md',root/'review/REPORT.md');add('review/thesis/phase5b.tex',root/'review/thesis/phase5b.tex');add('review/figure_source.py',root/'phase5b_runner/src/report5b.py')
  tables=root/'review/tables'
  for name in ('annual_metrics','linked_metrics'):
   source=tables/(name+'.json');rows=json.loads(source.read_text());aggregate('review/tables/'+name+'.json',[{k:v for k,v in row.items() if k!='seeds'} for row in rows],source)
  for name in ('intervals','sensitivity','selection'):
   source=tables/(name+'.json');aggregate('review/tables/'+name+'.json',json.loads(source.read_text()),source)
  source=tables/'expert_fits.json';fits=json.loads(source.read_text());keep=('fold','expert','scale','gain','active','status','one_class','training_hits','training_active','training_active_upper','training_active_lower','training_loss_all_hits','training_loss_active','validation_hits','validation_active','validation_loss_all_hits','validation_loss_active')
  aggregate('review/tables/expert_parameters.json',[{k:v for k,v in row.items() if k in keep} for row in fits],source)
  source=tables/'allocation_fits.json';rows=json.loads(source.read_text());keep=('fold','policy','weights','objective','uniform_objective','projected_residual','iterations','B_fit_hits');aggregate('review/tables/allocation_parameters.json',[{k:v for k,v in row.items() if k in keep} for row in rows],source)
  source=tables/'diagnostics.json';aggregate('review/tables/diagnostics_aggregate.json',_aggregate(json.loads(source.read_text())),source)
 manifest={'stage':stage,'status':'science_complete' if stage=='final_results' else 'incomplete','files':sources,'excluded':EXCLUDED,'manifest_counted_separately':True};payload['EXPORT_MANIFEST.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode();folder=root/'publication/snapshots'/stage
 if folder.exists():
  if folder.is_symlink():raise ValueError('unsafe existing snapshot')
  actual={p.relative_to(folder).as_posix():p.read_bytes() for p in folder.rglob('*') if p.is_file() and not p.is_symlink()}
  if actual!=payload:raise ValueError('immutable export snapshot changed')
 else:
  folder.parent.mkdir(mode=0o700,parents=True,exist_ok=True);tmp=Path(tempfile.mkdtemp(prefix='.'+stage+'-',dir=folder.parent))
  for name,data in sorted(payload.items()):
   p=tmp/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
   with p.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.rename(tmp,folder)
 names=[_dest(root)+stage+'/'+name for name in sorted(payload)];allow=root/'publication'/f'{stage}_allowlist.json'
 if allow.exists():
  if allow.is_symlink() or json.loads(allow.read_text())!=names:raise ValueError('publication allowlist changed')
 else:_atomic_json(allow,names)
 return payload
def verify_bytes(checkout,ref,payload,prefix):
 for name,data in sorted(payload.items()):
  path=prefix+name;remote=command(checkout,'git','show',ref+':'+path);oid=command(checkout,'git','hash-object','--stdin',input_bytes=data).decode().strip();actual=command(checkout,'git','rev-parse',ref+':'+path).decode().strip()
  if digest(remote)!=digest(data) or oid!=actual:raise ValueError('remote blob differs '+name)
def publish(root,stage,*,guard_check):
 root=Path(root).resolve(strict=True)
 if not callable(guard_check) or guard_check() is not True:raise RuntimeError('verified guard required')
 import receipt5b
 if receipt5b._scope(root)!='production':raise ValueError('synthetic results may never be published to the network')
 payload=prepare(root,stage);prefix=_dest(root)+stage+'/';pub=root/'publication';base=_checkout_base(root,True);checkout=base/'checkout'
 if checkout.is_symlink():raise ValueError('unsafe publication checkout')
 created=not checkout.exists()
 if created:
  command(base,'git','clone','--quiet','--single-branch','--branch','main','--filter=blob:none','--sparse',URL,'checkout')
  command(checkout,'git','sparse-checkout','set','thesis/publication','thesis/gate_hierarchical_moe/phase5b')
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
 git('sparse-checkout','add','thesis/publication','thesis/gate_hierarchical_moe/phase5b')
 for name,want in RULES.items():
  if sha(checkout/name)!=want:raise ValueError('publication workflow changed after remote update '+name)
 receipt_path=pub/'receipts'/(stage+'.json')
 if receipt_path.exists():
  old=json.loads(receipt_path.read_text());commit=old.get('commit')
  if old.get('status')!='verified' or old.get('stage')!=stage or old.get('verified_files')!=len(payload) or not isinstance(commit,str) or len(commit)!=40 or git('merge-base',commit,remote)!=commit:raise ValueError('existing publication receipt differs')
  if set(git('ls-tree','-r','--name-only',commit,'--',prefix).splitlines())!=allowed:raise ValueError('previous milestone inventory')
  verify_bytes(checkout,commit,payload,prefix);return old
 for name,data in payload.items():
  p=checkout/(prefix+name)
  if p.is_symlink() or p.resolve()!=checkout.resolve()/(prefix+name):raise ValueError('unsafe export path')
  if p.exists() and p.read_bytes()!=data:raise ValueError('would overwrite existing export '+name)
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
 args=('python3','thesis/publication/publish.py','--checkout',str(checkout),'--allowlist',str(pub/(stage+'_allowlist.json')))
 command(checkout,*args,'--dry-run');out=json.loads(command(checkout,*args,'--message','Publish Gate MoE Phase 5B '+stage+(' (incomplete)' if stage!='final_results' else '')).decode());commit=out['commit']
 if out['status'] not in ('published','unchanged') or git('ls-remote','--heads','origin','refs/heads/main').split()[0]!=commit:raise ValueError('remote identity')
 git('fetch','--no-tags','origin','refs/heads/main')
 if git('rev-parse','FETCH_HEAD')!=commit:raise ValueError('remote advanced during verification')
 if set(git('ls-tree','-r','--name-only',commit,'--',prefix).splitlines())!=allowed:raise ValueError('remote scope inventory')
 if out['status']=='published' and not set(git('diff','--name-only',commit+'^',commit).splitlines())<=allowed:raise ValueError('unapproved commit changes')
 verify_bytes(checkout,commit,payload,prefix);result={'status':'verified','stage':stage,'commit':commit,'url':'https://github.com/vertico-defi/btc-regime-moe/commit/'+commit,'verified_files':len(payload),'utc_verified':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())};_atomic_json(receipt_path,result);return result
def verify_all(root,*,guard_check,readonly=False):
 root=Path(root).resolve(strict=True)
 if not callable(guard_check) or guard_check() is not True:raise RuntimeError('verified guard required')
 checkout=_checkout_base(root,False)/'checkout';pub=root/'publication'
 def git(*args):return command(checkout,'git',*args).decode().strip()
 if git('remote','get-url','origin')!=URL or git('remote','get-url','--push','origin')!=URL:raise ValueError('unexpected remote')
 git('fetch','--no-tags','origin','refs/heads/main');remote=git('rev-parse','FETCH_HEAD')
 if git('ls-remote','--heads','origin','refs/heads/main').split()[0]!=remote:raise ValueError('remote advanced during verification')
 receipts={};previous=None
 for stage in STAGES:
  rec=json.loads((pub/'receipts'/f'{stage}.json').read_text());commit=rec['commit'];payload=prepare(root,stage);prefix=_dest(root)+stage+'/'
  if rec.get('status')!='verified' or rec.get('stage')!=stage or rec.get('verified_files')!=len(payload) or git('merge-base',commit,remote)!=commit or (previous and git('merge-base',previous,commit)!=previous):raise ValueError('publication ancestry '+stage)
  if set(git('ls-tree','-r','--name-only',commit,'--',prefix).splitlines())!={prefix+n for n in payload}:raise ValueError('milestone inventory '+stage)
  verify_bytes(checkout,commit,payload,prefix);receipts[stage]=rec;previous=commit
 result={'status':'pass','branch':'main','remote_main':remote,'scope':_dest(root),'milestones':receipts,'exclusions':EXCLUDED};path=root/'GITHUB_VERIFIED.json'
 if path.exists():
  old=json.loads(path.read_text())
  if old.get('status')!='pass' or old.get('branch')!='main' or old.get('scope')!=result['scope'] or old.get('milestones')!=receipts or git('merge-base',old['remote_main'],remote)!=old['remote_main']:raise ValueError('verified publication receipt changed')
  return old
 if readonly:raise ValueError('publication receipt missing')
 _atomic_json(path,result);return result
def attempt(root,stage,*,guard_check,retries=2):
 if type(retries) is not int or not 1<=retries<=3:raise ValueError('invalid retry bound')
 for i in range(retries):
  try:
   result=publish(root,stage,guard_check=guard_check);_atomic_json(Path(root)/'publication/status.json',{'status':'verified','stage':stage,'receipt':result});return result
  except Exception as e:
   _atomic_json(Path(root)/'publication/status.json',{'status':'pending','stage':stage,'reason':str(e)[:400],'attempt':i+1})
   if i+1<retries:time.sleep(3*(i+1))
 return None
