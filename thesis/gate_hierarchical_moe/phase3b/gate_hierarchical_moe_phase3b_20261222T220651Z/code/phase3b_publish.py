"""Scoped, aggregate-only Phase 3B GitHub publication."""
import csv,hashlib,json,os,re,subprocess,tempfile
from pathlib import Path
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];URL='https://github.com/vertico-defi/btc-regime-moe.git';BASELINE='e10eb467e805a21e061a3e5e5722e0d7a1bf76d3'
def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def atomic(p,x):
 tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n');os.replace(tmp,p)
def run(args,*,cwd,env):
 p=subprocess.run(args,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=120)
 if p.returncode:raise RuntimeError(args[0]+' '+(args[1] if len(args)>1 else '')+': '+p.stderr[-1200:].replace(str(Path.home()),'<HOME>'))
 return p.stdout.strip()
def publish(milestone='final_results'):
 env={k:v for k,v in os.environ.items() if k not in ('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR')};env.update(GIT_TERMINAL_PROMPT='0',GIT_CONFIG_COUNT='1',GIT_CONFIG_KEY_0='credential.helper',GIT_CONFIG_VALUE_0='!gh auth git-credential')
 checkout=Path(os.environ.get('PHASE3B_PUBLISH_CHECKOUT',str(Path(tempfile.gettempdir())/(P.name+'_publication'))))
 try:
  if not (checkout/'.git').exists():
   if checkout.exists() and any(checkout.iterdir()):raise ValueError('publication checkout directory is not empty')
   checkout.parent.mkdir(parents=True,exist_ok=True);run(['git','clone','--branch','main',URL,str(checkout)],cwd=checkout.parent,env=env)
  if run(['git','remote','get-url','origin'],cwd=checkout,env=env).removesuffix('.git')!=URL.removesuffix('.git'):raise ValueError('unexpected fetch URL')
  if run(['git','remote','get-url','--push','origin'],cwd=checkout,env=env).removesuffix('.git')!=URL.removesuffix('.git'):raise ValueError('unexpected push URL')
  if run(['git','status','--porcelain'],cwd=checkout,env=env):raise ValueError('publication checkout has unrelated changes')
  run(['git','fetch','--no-tags','origin','refs/heads/main'],cwd=checkout,env=env);run(['git','merge-base','--is-ancestor',BASELINE,'FETCH_HEAD'],cwd=checkout,env=env)
  if run(['git','rev-parse','HEAD'],cwd=checkout,env=env)!=run(['git','rev-parse','FETCH_HEAD'],cwd=checkout,env=env):run(['git','merge','--ff-only','FETCH_HEAD'],cwd=checkout,env=env)
  prefix=Path('thesis/gate_hierarchical_moe/phase3b')/P.name;manifest_path=checkout/prefix/'EXPORT_MANIFEST.json';m=json.loads(manifest_path.read_text()) if manifest_path.exists() else {'files':[]};by={x['export']:x for x in m['files']};files=[]
  for name in ('PROTOCOL.md','CONTINUATION.md','AMENDMENTS.md','RUNBOOK.md','STATUS.md','DESIGN_FROZEN.json','CONFIG_FROZEN.json','ENVIRONMENT.json','run_phase3b.sh'):
   q=P/name
   if q.is_file():files.append(q)
  shared={'clock.py','training_data.py','mixture.py','fit_core.py','preflight.py','inputs_f_reference.py','label_scan.py','phase1_models_ref.py','engine.py','simulator.py','verify.py','forecast_scoring.py','diagnostics_phase3a.py','evaluation_labels.py'}
  files.extend(x for x in (P/'code').iterdir() if x.is_file() and not x.is_symlink() and x.suffix=='.py' and (x.name.startswith('phase3b_') or x.name.startswith('test_phase3b') or x.name in shared))
  if milestone in ('verified_pilot','final_results'):
   pilot=P/'review/pilot_public_summary.json'
   if not pilot.is_file() or json.loads(pilot.read_text()).get('status')!='pass':raise ValueError('verified pilot public summary required')
   files.append(pilot)
  if milestone=='final_results':
   import zipfile,phase3b_package
   archive=P/phase3b_package.NAME;receipt=json.loads((P/'ARCHIVE_VERIFIED.json').read_text());evaluation=json.loads((P/'review/EVALUATION_COMMIT.json').read_text())
   if receipt.get('sha256')!=phase3b_package.sha(archive) or receipt.get('offline_recomputation')!='pass' or evaluation.get('status')!='pass' or evaluation.get('paired_rows')!=39:raise ValueError('verified final archive and evaluation required')
   phase3b_package.audit(archive)
   with zipfile.ZipFile(archive) as z:archived={x['path']:x['sha256'] for x in json.loads(z.read('MANIFEST.json'))}
   if archived.get('review/pilot_public_summary.json')!=phase3b_package.sha(P/'review/pilot_public_summary.json'):raise ValueError('pilot summary not archive-verified')
   approved=('REPORT.md','results_section.tex','standalone.tex','EVALUATION_COMMIT.json','annual_metrics.csv','linked_metrics.csv','annual_means.csv','linked_means.csv','paired.csv','paired_seed_year.csv','omission_summary.csv','learning.csv','learning_history_summary.csv','historical_controls.csv','bank_loss.csv','validation_winners.csv','diversity.csv','routing.csv','influence.csv','context.csv','forecast_scores.csv','reliability.csv','entry_groups.csv','trade_matching.csv','match_summary.csv','controls.csv')
   for name in approved:
    q=P/'review'/name
    if not q.is_file() or archived.get('review/'+name)!=phase3b_package.sha(q):raise ValueError('final aggregate missing or not archive-verified: '+name)
    files.append(q)
  paths=[]
  for src in sorted(files):
   rel=src.relative_to(P);data=src.read_bytes();text=data.decode('utf-8');treatment='unchanged'
   if re.search(r'/ho' r'me/[A-Za-z0-9._-]+|/Us' r'ers/[A-Za-z0-9._-]+|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----',text):raise ValueError('candidate requires manual sensitive-data review: '+rel.as_posix())
   if src.suffix=='.csv':
    rows=list(csv.reader(text.splitlines()));
    if rows and (len(set(rows[0]))!=len(rows[0]) or any(len(x)!=len(rows[0]) for x in rows)):raise ValueError('nonrectangular aggregate CSV: '+rel.as_posix())
    text=json.dumps({'columns':rows[0] if rows else [],'rows':rows[1:] if rows else []},ensure_ascii=False,separators=(',',':'))+'\n';rel=rel.with_suffix('.csv.json');treatment='CSV exported as JSON string columns and rows'
   out=checkout/prefix/rel;out.parent.mkdir(parents=True,exist_ok=True);export=text.encode('utf-8');out.write_bytes(export);key=(prefix/rel).as_posix();paths.append(key);by[key]={'source':(Path('experiments')/P.name/src.relative_to(P)).as_posix(),'export':key,'source_sha256':sha_bytes(data),'export_sha256':sha_bytes(export),'treatment':treatment}
  m['status']='Phase 3B '+milestone;m['files']=[by[k] for k in sorted(by)];manifest_path.parent.mkdir(parents=True,exist_ok=True);manifest_path.write_text(json.dumps(m,indent=2)+'\n');paths.append((prefix/'EXPORT_MANIFEST.json').as_posix())
  with tempfile.NamedTemporaryFile('w',suffix='.json',delete=False) as f:json.dump(sorted(paths),f);allow=f.name
  try:
   helper=checkout/'thesis/publication/publish.py';args=['python3',str(helper),'--checkout',str(checkout),'--allowlist',allow];run(args+['--dry-run'],cwd=checkout,env=env);raw=run(args+['--message','Publish Gate MoE Phase 3B '+milestone],cwd=checkout,env=env);receipt=json.loads(raw)
  finally:os.unlink(allow)
  if receipt['status'] not in ('published','unchanged'):raise ValueError('publication not verified')
  receipt['stage']=milestone;atomic(P/('github_'+milestone+'_status.json'),receipt);return receipt
 except Exception as e:
  receipt={'stage':milestone,'status':'pending','reason':str(e).replace(str(Path.home()),'<HOME>')[:1000]};atomic(P/('github_'+milestone+'_status.json'),receipt);return receipt
