"""Scoped, immutable-snapshot GitHub publication for Phase 4A."""
import hashlib,json,os,re,subprocess,time
from pathlib import Path
from inputs4a import ROOT,RUN
from feature_stage4a import sha,atomic
URL='https://github.com/vertico-defi/btc-regime-moe.git'
DEST=f'thesis/gate_hierarchical_moe/phase4a/{RUN}/'
STAGES=('implementation','pilot','final_results')
ORIGINAL_COMMIT='0c6c7963a49adf6deacca731058482e5fa708773'
ORIGINAL_DESIGN='76f57b20bad1ca89198bf0a65ff0089295923ae208a32a3f705cb0fe183343c3'
AMENDED='amended_x0/'
# Previously reviewed workflow hashes; a changed workflow requires review.
RULES={'AGENTS.md':'629ec6a84cfeb46855dc436d93ba42625a868bf75d0c7d578fed4cb94793382b',
       'thesis/publication/README.md':'b5fef9ee51cf60e3ab9ab60893cf6f5f47b104a5c8eb56a50c776f4ec4a9481b',
       'thesis/publication/publish.py':'0015461f94d4a4c9081619269b78be1ee71e10684bb5c62da508dd1bbf48df87'}

def command(cwd,*args,input_bytes=None):
 p=subprocess.run(args,cwd=cwd,input=input_bytes,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=420,env={**os.environ,'GIT_TERMINAL_PROMPT':'0','GH_PROMPT_DISABLED':'1'})
 if p.returncode:
  lines=p.stderr.decode(errors='replace').strip().splitlines();reason=re.sub(r'https?://\S+','[remote]',lines[-1])[:220] if lines else 'exit '+str(p.returncode)
  raise RuntimeError(args[0]+' '+reason)
 return p.stdout

def _hash(data):return hashlib.sha256(data).hexdigest()

def _redact(data):
 text=data.decode('utf8');text=text.replace(str(ROOT),'<RUN>').replace(str(Path.home()),'<HOME>').replace('<PROJECT_ROOT>','<PROJECT_ROOT>').replace('<DOWNLOADS>','<DOWNLOADS>')
 if '\x00' in text or re.search(r'/ho' r'me/[^/\s]+|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}',text):raise ValueError('sensitive export text')
 return text.encode()

def prepare(stage):
 if stage not in STAGES:raise ValueError('unknown publication stage')
 folder=ROOT/'publication/snapshots'/stage;manifest=folder/'EXPORT_MANIFEST.json'
 cached=None
 if manifest.exists():
  if folder.is_symlink() or manifest.is_symlink():raise ValueError('unsafe publication snapshot')
  meta=json.loads(manifest.read_text());cached={}
  if meta.get('stage')!=stage:raise ValueError('wrong publication snapshot')
  for name,item in meta['files'].items():
   p=folder/name
   if name=='EXPORT_MANIFEST.json' or Path(name).is_absolute() or '..' in Path(name).parts or p.is_symlink() or not p.resolve().is_relative_to(folder.resolve()) or sha(p)!=item['export_sha256']:raise ValueError('immutable export changed')
   cached[name]=p.read_bytes()
  cached['EXPORT_MANIFEST.json']=manifest.read_bytes()
  if stage=='implementation':return cached
 design=ROOT/'DESIGN_FROZEN.json';code=ROOT/'CODE_MANIFEST.json'
 if not design.is_file() or not code.is_file():raise RuntimeError('implementation publication requires a complete frozen design and code manifest')
 d=json.loads(design.read_text());inventory=json.loads(code.read_text())
 if d.get('status')!='frozen_complete' or d.get('pipeline_integrated') is not True:raise ValueError('implementation not yet complete')
 payload={};sources={}
 def add(name,path):
  if name.startswith('/') or '..' in Path(name).parts or name in payload or path.is_symlink() or not path.is_file():raise ValueError('unsafe export path')
  raw=path.read_bytes()
  if len(raw)>5*1024*1024:raise ValueError('export too large')
  content=_redact(raw);payload[name]=content;sources[name]={'source_sha256':_hash(raw),'export_sha256':_hash(content),'sanitization':'redacted home and project paths' if raw!=content else 'none'}
 add('PROTOCOL.md',ROOT/'PROTOCOL.md');add('DESIGN_FROZEN.json',design);add('CODE_MANIFEST.json',code)
 amendments=d.get('amendment_sha256',{})
 if 'predecessor_design_sha256' in d:
  if stage=='implementation':raise ValueError('original implementation snapshot required')
  if d['predecessor_design_sha256']!=ORIGINAL_DESIGN or set(amendments)!={'legacy','x0_amendment_proposal.json'}:raise ValueError('invalid amendment chain')
  proposal=ROOT/'x0_amendment_proposal.json';seal=ROOT/'x0_amendment_seal.json'
  add(proposal.name,proposal);add(seal.name,seal)
  plan=json.loads(payload[proposal.name]);receipt=json.loads(payload[seal.name])
  if sha(proposal)!=amendments[proposal.name] or plan.get('original_design_sha256')!=ORIGINAL_DESIGN or plan.get('schema')!='phase4a-implementation-amendment-v1' or plan.get('scientific_definition_changed') is not False:raise ValueError('wrong X0 amendment proposal')
  if receipt.get('status')!='sealed' or receipt.get('amended_design_sha256')!=sha(design) or receipt.get('predecessor_design_sha256')!=ORIGINAL_DESIGN or receipt.get('proposal_sha256')!=sha(proposal):raise ValueError('wrong X0 amendment seal')
  amendments=amendments['legacy']
 for name,want in amendments.items():
  p=ROOT/name
  if not re.fullmatch(r'amendments/[A-Za-z0-9_]+/AMENDMENT\.json',name) or sha(p)!=want:raise ValueError('amendment identity mismatch')
  add(name,p)
 for name,want in inventory.items():
  if name!='launch.sh' and not re.fullmatch(r'src/[A-Za-z0-9_]+\.py',name):raise ValueError('unexpected code manifest member')
  p=ROOT/'phase4a_runner'/name
  if sha(p)!=want:raise ValueError('frozen implementation changed')
  add(name,p)
 if stage in ('pilot','final_results'):
  pilot=ROOT/'pilot/INTEGRATED_VERIFIED.json'
  q=json.loads(pilot.read_text())
  if q.get('status')!='pass' or q.get('design_sha256')!=sha(design):raise ValueError('pilot not verified for current design')
  # The private pilot details may contain individual timestamps; publish only counts and status.
  src=pilot.read_bytes();q=json.loads(src);safe=json.dumps({'status':'pass','canonical_accounts':q['canonical_accounts'],'aliases':q['aliases'],'recovery':q['recovery']},sort_keys=True,indent=2).encode();payload['verification/pilot_summary.json']=safe;sources['verification/pilot_summary.json']={'source_sha256':_hash(src),'export_sha256':_hash(safe),'sanitization':'aggregate counts only'}
 if stage=='final_results':
  science=ROOT/'SCIENCE_COMPLETE.json';archive=ROOT/'ARCHIVE_VERIFIED.json'
  if json.loads(science.read_text()).get('status')!='pass' or json.loads(archive.read_text()).get('status')!='pass':raise ValueError('final scientific or archive verification missing')
  for rel in ('REPORT.md','results_section.tex','standalone.tex','tables/intervals.json','tables/annual_summary.csv','tables/linked_summary.csv','tables/slice_2024_2025_summary.csv','tables/gating_summary.csv','tables/trading_summary.csv','tables/diversity_summary.csv','tables/matching_summary.csv','tables/scoring_summary.csv','tables/model_summary.csv','tables/expert_scoring_summary.csv','tables/gate_context_summary.csv','REPRODUCE.md','feature_dictionary.md','formula_registry.json','environment.json','count_ledger.json','diagnostics/feature_diagnostics.json'):
   add('review/'+rel,ROOT/'review'/rel)
  if 'predecessor_design_sha256' in d:
   add('review/diagnostics/x0_lineage.json',ROOT/'review/diagnostics/x0_lineage.json')
  # Seed-specific account metrics stay local; publish aggregate contrast sensitivities only.
  original=ROOT/'review/tables/sensitivity.json';rows=json.loads(original.read_text())
  clean=[{k:v for k,v in row.items() if k not in ('seed_42','seed_43','seed_44')} for row in rows]
  name='review/tables/sensitivity_aggregate.json';data=(json.dumps(clean,sort_keys=True,indent=2)+'\n').encode();payload[name]=data;sources[name]={'source_sha256':sha(original),'export_sha256':_hash(data),'sanitization':'seed-specific values removed'}
  name='review/FIGURES.md';data=b'Figure source is included in src/report4a.py. Binary figures and the private review archive remain local.\n';payload[name]=data;sources[name]={'source_sha256':_hash(data),'export_sha256':_hash(data),'sanitization':'none'}
 snapshot={'stage':stage,'status':'science_complete' if stage=='final_results' else 'incomplete','files':sources,'excluded':['raw observations','individual records','daily returns','checkpoints','binary files','archives','credentials','operational logs'],'manifest_counted_separately':True}
 if cached is not None:
  expected={**payload,'EXPORT_MANIFEST.json':(json.dumps(snapshot,sort_keys=True,indent=2)+'\n').encode()}
  if cached!=expected:raise ValueError('stale export snapshot for '+stage)
  return cached
 folder.mkdir(mode=0o700,parents=True,exist_ok=False)
 for name,data in payload.items():
  p=folder/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(data)
 manifest.write_text(json.dumps(snapshot,sort_keys=True,indent=2)+'\n');payload['EXPORT_MANIFEST.json']=manifest.read_bytes();return payload

def verify_bytes(checkout,ref,payload):
 for name,data in sorted(payload.items()):
  rel=DEST+name;remote=command(checkout,'git','show',ref+':'+rel)
  oid=command(checkout,'git','hash-object','--stdin',input_bytes=data).decode().strip()
  remote_oid=command(checkout,'git','rev-parse',ref+':'+rel).decode().strip()
  if _hash(remote)!=_hash(data) or oid!=remote_oid:raise ValueError('remote export hash mismatch '+name)

def _tree(stage):
 original=prepare('implementation')
 if json.loads(original['EXPORT_MANIFEST.json'])['files']['DESIGN_FROZEN.json']['source_sha256']!=ORIGINAL_DESIGN:raise ValueError('wrong original implementation snapshot')
 if stage=='implementation':return original
 updated=prepare(stage)
 if json.loads(updated['DESIGN_FROZEN.json']).get('predecessor_design_sha256')!=ORIGINAL_DESIGN:raise ValueError('amended design required for publication')
 if json.loads(original['DESIGN_FROZEN.json']).get('amendment_sha256',{})!=json.loads(updated['DESIGN_FROZEN.json'])['amendment_sha256']['legacy']:raise ValueError('legacy amendment chain changed')
 return {**original,**{AMENDED+k:v for k,v in updated.items()}}

def publish(stage):
 tree=_tree(stage);payload={k:v for k,v in tree.items() if k.startswith(AMENDED)}
 pub=ROOT/'publication';pub.mkdir(mode=0o700,exist_ok=True);checkout=pub/'checkout'
 if not checkout.exists():command(pub,'git','clone','--quiet','--single-branch','--branch','main','--filter=blob:none','--sparse',URL,'checkout');command(checkout,'git','sparse-checkout','set','thesis/publication','thesis/gate_hierarchical_moe/phase4a')
 def git(*args):return command(checkout,'git',*args).decode().strip()
 if git('remote','get-url','origin')!=URL or git('remote','get-url','--push','origin')!=URL or git('branch','--show-current')!='main':raise ValueError('unexpected publication checkout')
 if git('diff','--cached','--name-only'):raise ValueError('unrelated staged work')
 if any(not line.split(maxsplit=1)[-1].startswith(DEST+AMENDED) for line in git('status','--porcelain','--untracked-files=all').splitlines()):raise ValueError('unrelated working changes')
 for path,want in RULES.items():
  if sha(checkout/path)!=want:raise ValueError('publication workflow changed; review '+path)
 remote=git('ls-remote','--heads','origin','refs/heads/main').split()[0];head=git('rev-parse','HEAD')
 if head!=remote:
  git('fetch','--no-tags','origin','refs/heads/main')
  if git('merge-base',head,remote)==head:git('merge','--ff-only',remote)
  elif git('rev-parse',head+'^')!=remote:raise ValueError('remote divergence; preserve pending commit')
 original=_tree('implementation');base={DEST+k for k in original}
 if git('merge-base',ORIGINAL_COMMIT,remote)!=ORIGINAL_COMMIT or set(git('ls-tree','-r','--name-only',ORIGINAL_COMMIT,'--',DEST).splitlines())!=base:raise ValueError('original publication not verified')
 verify_bytes(checkout,ORIGINAL_COMMIT,original)
 if stage=='implementation':
  return {'status':'verified','stage':stage,'commit':ORIGINAL_COMMIT,'url':'https://github.com/vertico-defi/btc-regime-moe/commit/'+ORIGINAL_COMMIT,'verified_files':len(base),'utc_verified':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
 names=sorted(DEST+k for k in payload);previous=set(git('ls-tree','-r','--name-only','HEAD','--',DEST).splitlines())
 prior=_tree('pilot') if stage=='final_results' else original
 if previous=={DEST+k for k in tree}:verify_bytes(checkout,'HEAD',tree)
 elif previous=={DEST+k for k in prior}:verify_bytes(checkout,'HEAD',prior)
 else:raise ValueError('unexpected existing scoped files')
 if git('rev-parse','HEAD')!=remote and not set(git('diff','--name-only',remote,'HEAD').splitlines())<=set(names):raise ValueError('unrelated pending commit')
 for name,data in payload.items():
  p=checkout/(DEST+name)
  if p.resolve()!=checkout.resolve()/(DEST+name) or p.is_symlink():raise ValueError('unsafe export target')
  if p.exists() and p.read_bytes()!=data and not (name==AMENDED+'EXPORT_MANIFEST.json' and p.read_bytes()==prior.get(name)):raise ValueError('would overwrite changed export')
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
 allow=pub/(stage+'_allowlist.json');allow.write_text(json.dumps(names,indent=2)+'\n');args=('python3','thesis/publication/publish.py','--checkout',str(checkout),'--allowlist',str(allow))
 command(checkout,*args,'--dry-run');out=json.loads(command(checkout,*args,'--message','Publish Gate MoE Phase 4A '+stage+(' (incomplete)' if stage!='final_results' else '')).decode());commit=out['commit']
 if out['status'] not in ('published','unchanged') or git('ls-remote','--heads','origin','refs/heads/main').split()[0]!=commit:raise ValueError('remote commit verification failed')
 git('fetch','--no-tags','origin','refs/heads/main')
 if git('rev-parse','FETCH_HEAD')!=commit:raise ValueError('remote moved during verification')
 if set(git('ls-tree','-r','--name-only',commit,'--',DEST).splitlines())!=base|set(names):raise ValueError('remote export membership mismatch')
 if out['status']=='published' and not set(git('diff','--name-only',commit+'^',commit).splitlines())<=set(names):raise ValueError('unexpected commit diff')
 verify_bytes(checkout,commit,tree)
 return {'status':'verified','stage':stage,'commit':commit,'url':'https://github.com/vertico-defi/btc-regime-moe/commit/'+commit,'verified_files':len(names),'utc_verified':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}

def attempt(stage):
 if stage not in STAGES:raise ValueError('unknown stage')
 status=ROOT/'github_status.json';state=json.loads(status.read_text()) if status.exists() else {'verified':{}}
 for current in STAGES[:STAGES.index(stage)+1]:
  if current in state['verified']:continue
  for retry in range(2):
   try:
    record=publish(current);state['verified'][current]=record;state.update(status='verified',stage=current,reason=None);atomic('github_status.json',state);break
   except Exception as exc:
    state.update(status='pending',stage=current,reason=str(exc)[:400]);atomic('github_status.json',state)
    if retry:return False
    time.sleep(3)
 return True

def final_audit():
 state=json.loads((ROOT/'github_status.json').read_text())
 if set(state['verified'])!=set(STAGES):raise ValueError('publication milestones incomplete')
 checkout=ROOT/'publication/checkout'
 def git(*args):return command(checkout,'git',*args).decode().strip()
 git('fetch','--no-tags','origin','refs/heads/main');remote=git('rev-parse','FETCH_HEAD')
 if remote!=git('ls-remote','--heads','origin','refs/heads/main').split()[0]:raise ValueError('remote moved')
 previous=None
 for stage in STAGES:
  commit=state['verified'][stage]['commit'];payload=_tree(stage)
  if stage=='implementation' and commit!=ORIGINAL_COMMIT:raise ValueError('wrong implementation milestone')
  if git('merge-base',commit,remote)!=commit or (previous and git('merge-base',previous,commit)!=previous):raise ValueError('publication ancestry mismatch')
  if set(git('ls-tree','-r','--name-only',commit,'--',DEST).splitlines())!={DEST+k for k in payload}:raise ValueError('milestone export membership mismatch')
  verify_bytes(checkout,commit,payload);previous=commit
 final=_tree('final_results')
 if set(git('ls-tree','-r','--name-only',remote,'--',DEST).splitlines())!={DEST+k for k in final}:raise ValueError('remote scope changed')
 verify_bytes(checkout,remote,final)
 return {'status':'verified','branch':'main','remote_main':remote,'scope':DEST,'verified':state['verified']}
