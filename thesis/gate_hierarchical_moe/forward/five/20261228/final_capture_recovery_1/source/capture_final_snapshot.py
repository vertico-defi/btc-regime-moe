"""Capture and partially reconcile final original-cohort evidence after retirement.

This never stops a service or authorizes handover. The production entry point
requires the disabled original service and its exclusive writer lease. Outputs
are private, additive, and explicitly not final-report acceptance.
"""
import builtins,hashlib,json,os,shutil,sqlite3,stat,sys,types
from pathlib import Path
import final_checkpoint_identity as identity
import final_snapshot_reconcile as reconciliation
import final_coverage
import service_identity
from five_pilot_plan import evaluate
ROOT=Path(__file__).resolve().parents[1]

def sha(raw):return hashlib.sha256(raw).hexdigest()
def _write(path,data):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
def _json(value):return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()

class RetainConnection:
 def __init__(self,db):self.db=db
 def __getattr__(self,name):return getattr(self.db,name)
 def close(self):pass

def summarize_retained(statement,folder,db):
 """Use the authenticated statement implementation with the caller's snapshot."""
 actual=statement.sqlite3;statement.sqlite3=types.SimpleNamespace(connect=lambda *a,**k:RetainConnection(db))
 try:return statement.summarize(folder)
 finally:statement.sqlite3=actual

def load_verified_statement(legacy,expected):
 """Load authenticated legacy code without replacing the worker's imports."""
 legacy=Path(legacy).absolute();paths=[legacy/x for x in ('statement.py','account.py','monitor.py')]
 if {p.name:identity.sha(p) for p in paths}!=expected:raise ValueError('legacy source identity differs')
 account=types.ModuleType('_five_original_account');account.__file__=str(legacy/'account.py')
 exec(compile((legacy/'account.py').read_bytes(),account.__file__,'exec'),account.__dict__)
 statement=types.ModuleType('_five_original_statement');statement.__file__=str(legacy/'statement.py');safe_builtins=dict(vars(builtins));default_import=builtins.__import__
 def scoped_import(name,globals=None,locals=None,fromlist=(),level=0):
  if name=='account' and level==0:return account
  return default_import(name,globals,locals,fromlist,level)
 safe_builtins['__import__']=scoped_import;statement.__dict__['__builtins__']=safe_builtins
 exec(compile((legacy/'statement.py').read_bytes(),statement.__file__,'exec'),statement.__dict__)
 if statement.Account is not account.Account or {p.name:identity.sha(p) for p in paths}!=expected:raise ValueError('legacy source changed during loading')
 return statement

def _capture(dbpath,destination,interim_raw,receipt_raw,observe,source_paths,summarize):
 """Connected capture core; callbacks permit isolated tests, not authorization."""
 dbpath=Path(dbpath).absolute();destination=Path(destination).absolute()
 if dbpath.resolve()!=dbpath or dbpath.is_symlink() or destination.exists() or destination.is_symlink():raise ValueError('unsafe source or existing destination')
 interim=json.loads(interim_raw);receipt=json.loads(receipt_raw);first=observe()
 if first.get('status')!='inactive_service_and_exclusive_lock_verified_only' or first.get('owner_pid')!=receipt.get('lease_owner_pid'):raise ValueError('retirement and lease identity required')
 if receipt.get('status')!='final_checkpoint_identity_only_not_retirement_proof' or receipt.get('interim_binding',{}).get('snapshot_sha256')!=sha(interim_raw):raise ValueError('checkpoint receipt or interim binding differs')
 sources={Path(p).name:identity.sha(Path(p)) for p in source_paths}
 if len(sources)!=len(source_paths) or sources!=receipt.get('source_sha256') or sources!=interim.get('source_code_sha256'):raise ValueError('source identities differ')
 before=dbpath.stat(follow_symlinks=False)
 if not stat.S_ISREG(before.st_mode) or before.st_uid!=os.getuid() or before.st_nlink!=1 or (before.st_dev,before.st_ino)!=(receipt.get('journal_device'),receipt.get('journal_inode')):raise ValueError('unsafe or unbound journal identity')
 db=sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True,timeout=5)
 try:
  db.execute('PRAGMA query_only=ON')
  rows=summarize(db)
  if not db.in_transaction:raise ValueError('summary did not retain a read transaction')
  meta=dict(db.execute("SELECT k,v FROM meta WHERE k IN ('signature','checkpoint')"))
  if set(meta)!={'signature','checkpoint'} or sha(meta['signature'].encode())!=receipt.get('signature_sha256') or sha(meta['checkpoint'].encode())!=receipt.get('checkpoint_sha256'):raise ValueError('checkpoint or signature hash differs')
  signature=json.loads(meta['signature']);checkpoint=json.loads(meta['checkpoint']);cutoff=checkpoint.get('t')
  if cutoff!=receipt.get('cutoff_ms') or db.execute('SELECT max(t) FROM grid').fetchone()[0]!=cutoff:raise ValueError('final cutoff differs')
  events=[list(row) for row in db.execute('SELECT t,account,data FROM events WHERE t<=? ORDER BY t,rowid',(cutoff,))]
  minutes=[]
  for t,payload in db.execute('SELECT t,data FROM minutes WHERE t<=? ORDER BY t',(cutoff,)):
   decision=json.loads(payload)
   if decision.get('t')!=t:raise ValueError('decision timestamp differs')
   minutes.append({'t':t,'finished_ms':decision.get('finished_ms'),'on_time':decision.get('on_time')})
  sessions=[{'t':t,'pid':pid,'event':event} for t,pid,event in db.execute('SELECT t,pid,event FROM sessions ORDER BY t,rowid')]
  coverage=final_coverage.summarize(cutoff,rows,minutes,sessions,events,checkpoint['missed'])
  start=db.execute('SELECT min(t) FROM grid').fetchone()[0];day=86400000
  marks=[[t,db.execute('SELECT bid,ask FROM grid WHERE t=?',(t,)).fetchone()] for t in range(((start+day-1)//day)*day,cutoff+1,day)]
  last=observe();after=dbpath.stat(follow_symlinks=False)
  if first!=last or (before.st_dev,before.st_ino,before.st_nlink)!=(after.st_dev,after.st_ino,after.st_nlink):raise ValueError('service, lease or journal identity changed')
  if sources!={Path(p).name:identity.sha(Path(p)) for p in source_paths}:raise ValueError('source changed during capture')
 finally:db.close()
 snapshot={'kind':'final_after_retirement','signature':signature,'checkpoint':checkpoint,'checkpoint_raw':meta['checkpoint'],'events':events,'minute_metadata':minutes,'session_metadata':sessions,'coverage':coverage,'midnight_marks':marks,'source_code_sha256':sources,'rows':rows}
 raw=_json(snapshot);partial=reconciliation.reconcile(interim_raw,raw,receipt_raw)
 destination.mkdir(mode=0o700)
 _write(destination/'final_snapshot.json',raw);_write(destination/'partial_reconciliation.json',_json(partial));_write(destination/'coverage.json',_json(coverage))
 manifest={'status':'private_final_snapshot_partial_verification_only','files':{'final_snapshot.json':sha(raw),'partial_reconciliation.json':sha((destination/'partial_reconciliation.json').read_bytes()),'coverage.json':sha((destination/'coverage.json').read_bytes())},'checkpoint_receipt_sha256':sha(receipt_raw),'interim_snapshot_sha256':sha(interim_raw),'limitations':['Not final report or retirement acceptance.','Independent journal, accounting and report verification remain required.']}
 _write(destination/'MANIFEST.json',_json(manifest));fd=os.open(destination,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(fd)
 finally:os.close(fd)
 return {'status':manifest['status'],'accounts':partial['accounts'],'destination':str(destination),'manifest_sha256':sha((destination/'MANIFEST.json').read_bytes())}

def verify_existing(destination,interim_raw,receipt_raw):
 """Recheck a completed private capture without reading or controlling a service.

 An incomplete directory is preserved and rejected. The caller must separately
 authenticate the receipt, retirement and report; this is not acceptance.
 """
 destination=Path(destination).absolute();base=ROOT.parent.parent/'thesis_evidence/gate_forward_original18';synthetic=ROOT/'tmp/synthetic'
 if (destination.parent!=base and synthetic not in destination.parents) or destination.resolve()!=destination or destination.is_symlink() or destination.stat().st_uid!=os.getuid() or destination.stat().st_mode&0o077:raise ValueError('unsafe existing capture scope')
 if not isinstance(interim_raw,bytes) or not isinstance(receipt_raw,bytes):raise ValueError('raw bound evidence required')
 def read(name):
  path=destination/name
  if path.is_symlink() or not path.is_file():raise ValueError('incomplete or unsafe capture')
  fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
  with os.fdopen(fd,'rb') as f:
   st=os.fstat(f.fileno())
   if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1:raise ValueError('unsafe capture file')
   return f.read()
 manifest_raw=read('MANIFEST.json');manifest=json.loads(manifest_raw);names=('final_snapshot.json','partial_reconciliation.json','coverage.json')
 if manifest.get('status')!='private_final_snapshot_partial_verification_only' or not isinstance(manifest.get('files'),dict) or set(manifest['files'])!=set(names) or manifest.get('checkpoint_receipt_sha256')!=sha(receipt_raw) or manifest.get('interim_snapshot_sha256')!=sha(interim_raw):raise ValueError('capture manifest or evidence binding differs')
 data={name:read(name) for name in names}
 if any(sha(data[name])!=manifest['files'][name] for name in names):raise ValueError('capture file hash differs')
 snapshot=json.loads(data['final_snapshot.json']);partial=reconciliation.reconcile(interim_raw,data['final_snapshot.json'],receipt_raw)
 if json.loads(data['partial_reconciliation.json'])!=partial:raise ValueError('saved reconciliation differs')
 coverage=final_coverage.summarize(snapshot['checkpoint']['t'],snapshot['rows'],snapshot['minute_metadata'],snapshot['session_metadata'],snapshot['events'],snapshot['checkpoint']['missed'])
 if snapshot.get('coverage')!=coverage or json.loads(data['coverage.json'])!=coverage:raise ValueError('saved coverage differs')
 return {'status':'partial_capture_integrity_only','accounts':partial['accounts'],'manifest_sha256':sha(manifest_raw),'limitations':['Receipt authenticity, retirement, independent journal verification and report acceptance remain required.']}

def capture_original(lease,receipt_path,interim_dir,destination):
 """Production entry, callable only while the real original lease remains held."""
 project=ROOT.parent.parent;legacy=ROOT.parent/'gate_moe_forward';base=project/'thesis_evidence/gate_forward_original18';receipt_path=Path(receipt_path).absolute();interim_dir=Path(interim_dir).absolute();destination=Path(destination).absolute()
 if Path(sys.executable).resolve()!=(ROOT.parent/'macrohft_benchmark/.venv311/bin/python').resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
 if project!=Path.home()/'TradingUni' or Path(lease.path).absolute()!=legacy/'paper_state/writer.lock' or receipt_path.parent!=base or destination.parent!=base or base.resolve()!=base or base.is_symlink() or base.stat().st_uid!=os.getuid() or base.stat().st_mode&0o077:raise ValueError('unsafe final capture scope')
 if receipt_path.is_symlink() or not receipt_path.is_file():raise ValueError('missing final identity receipt')
 budget=evaluate()
 if budget.get('status')!='pilot_preflight_pass_pending_independent_review' or not all(budget.get('checks',{}).values()) or shutil.disk_usage(ROOT).free<budget['required_free_bytes']+64*1024**2:raise ValueError('protected storage allowance unavailable')
 interim=identity.verified_interim(base,interim_dir);interim_raw=(interim_dir/'committed_snapshot.json').read_bytes();receipt_raw=receipt_path.read_bytes();receipt=json.loads(receipt_raw);sources=[legacy/x for x in ('statement.py','account.py','monitor.py')]
 if receipt.get('interim_binding',{}).get('manifest_sha256')!=interim['manifest_sha256'] or {p.name:identity.sha(p) for p in sources}!=interim['source_sha256']:raise ValueError('unverified source or interim manifest')
 # Check the real state and held lease before importing the authenticated source.
 observe=lambda:service_identity.observe_original_retired(project,lease)
 if observe().get('status')!='inactive_service_and_exclusive_lock_verified_only':raise ValueError('original retirement not verified')
 statement=load_verified_statement(legacy,interim['source_sha256'])
 def summarize(db):return summarize_retained(statement,legacy/'paper_state',db)
 return _capture(legacy/'paper_state/paper.sqlite3',destination,interim_raw,receipt_raw,observe,sources,summarize)
