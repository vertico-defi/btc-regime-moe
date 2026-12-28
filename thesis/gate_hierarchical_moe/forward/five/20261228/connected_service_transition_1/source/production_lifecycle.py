"""Read-only production lifecycle evidence and heartbeat observation.

This module cannot stop a service, acquire the legacy lease, enroll accounts,
resolve the publisher dependency or authorize a handover. The active worker
does not yet accept this production scope; a separately verified controller and
publisher resolution are mandatory before any integration can be enabled.
"""
import hashlib,json,os,sqlite3,stat,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent
sys.path.append(str(EX/'gate_moe_forward_expanded/src'))
import guard4b,legacy_boundary_check,service_identity
from final_checkpoint_identity import verified_interim,sha
from flock_ownership import held
from successor_heartbeat import check as heartbeat

def receipt_bytes(path):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
 with os.fdopen(fd,'rb') as stream:
  info=os.fstat(stream.fileno())
  if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode&0o077 or info.st_nlink!=1 or info.st_size>65536:raise ValueError('unsafe final identity receipt')
  raw=stream.read(65537)
  if len(raw)!=info.st_size:raise ValueError('final identity receipt changed')
 return raw,(info.st_dev,info.st_ino)

def standby_panel_matches(panel,state_path,folder,pid,ticks,identity):
 """Recognize a fresh data-only panel without treating it as a heartbeat."""
 try:
  def read(path):
   fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
   with os.fdopen(fd,'r') as stream:
    info=os.fstat(stream.fileno())
    if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode&0o077:raise ValueError('unsafe standby metadata')
    return json.load(stream)
  state=read(state_path);data=read(panel);ident=identity(pid);last=data.get('last_slot_ms');now=time.time_ns()//1000000;risk=data.get('risk')
  return state.get('status')=='data_only_standby_running' and Path(state.get('folder','')).absolute()==Path(folder).absolute() and state.get('worker_pid')==pid and state.get('worker_start_ticks')==ticks and isinstance(ident,dict) and ident.get('pid')==pid and ident.get('ticks')==ticks and ident.get('state') in ('R','S','D','I') and data.get('scope')=='DATA-ONLY STANDBY' and data.get('running') is True and data.get('writer_pid')==pid and type(data.get('accounts')) is int and data['accounts']==0 and data.get('ready') is True and type(last) is int and 0<=now-last<=3000 and isinstance(risk,dict) and risk.get('alerts')==[]
 except (OSError,ValueError,TypeError,AttributeError,KeyError):return False

class RetirementEvidence:
 """Authenticate a closed journal and final identity against fixed sources."""
 def __init__(self,lease,dbpath,receipt,expected_sha,interim,source_paths,observer,*,owner_pid=None,lock_check=None):
  self.lease=lease;self.dbpath=Path(dbpath).absolute();self.receipt=Path(receipt).absolute();self.observer=observer;self.source_paths=tuple(Path(p).absolute() for p in source_paths)
  if owner_pid is None:
   if lock_check is not None:raise ValueError('external lock check requires an owner identity')
   owner_pid=os.getpid();lock_check=lambda:held(lease.path,lease.file,lease.identity,lease.pid)
  if type(owner_pid) is not int or owner_pid<=0 or not callable(lock_check):raise ValueError('invalid lock owner verification')
  self.owner_pid=owner_pid;self.lock_check=lock_check
  if not isinstance(expected_sha,str) or len(expected_sha)!=64 or any(c not in '0123456789abcdef' for c in expected_sha):raise ValueError('invalid final receipt hash')
  before=observer();raw,self.receipt_identity=receipt_bytes(self.receipt)
  if before.get('status')!='inactive_service_and_exclusive_lock_verified_only' or hashlib.sha256(raw).hexdigest()!=expected_sha:raise ValueError('retirement evidence is not authenticated')
  doc=json.loads(raw);binding={k:interim[k] for k in ('cutoff_ms','snapshot_sha256','manifest_sha256')}
  if doc.get('status')!='final_checkpoint_identity_only_not_retirement_proof' or type(doc.get('accounts')) is not int or doc['accounts']!=18 or any(type(doc.get(k)) is not int or doc[k]!=0 for k in ('exposed_accounts','pending_accounts','halted_accounts')) or type(doc.get('lease_owner_pid')) is not int or doc['lease_owner_pid']!=owner_pid or doc.get('interim_binding')!=binding or type(doc.get('cutoff_ms')) is not int or doc['cutoff_ms']<interim['cutoff_ms']:raise ValueError('final identity receipt is inconsistent')
  if self.dbpath.resolve()!=self.dbpath or self.dbpath.is_symlink():raise ValueError('unsafe original journal')
  info=self.dbpath.stat(follow_symlinks=False)
  if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_nlink!=1 or (info.st_dev,info.st_ino)!=(doc.get('journal_device'),doc.get('journal_inode')):raise ValueError('original journal identity differs')
  if any(p.is_symlink() or p.resolve()!=p or not p.is_file() for p in self.source_paths):raise ValueError('unsafe original source path')
  current_sources={p.name:sha(p) for p in self.source_paths}
  if len(current_sources)!=len(self.source_paths) or current_sources!=doc.get('source_sha256') or current_sources!=interim['source_sha256']:raise ValueError('original source provenance differs')
  db=sqlite3.connect(self.dbpath.as_uri()+'?mode=ro',uri=True,timeout=5)
  try:
   db.execute('PRAGMA query_only=ON');db.execute('BEGIN');meta=dict(db.execute("SELECT k,v FROM meta WHERE k IN ('signature','checkpoint')"));end=db.execute('SELECT max(t) FROM grid').fetchone()[0]
   if set(meta)!={'signature','checkpoint'} or hashlib.sha256(meta['signature'].encode()).hexdigest()!=doc.get('signature_sha256') or hashlib.sha256(meta['checkpoint'].encode()).hexdigest()!=doc.get('checkpoint_sha256'):raise ValueError('final checkpoint hash differs')
   signature=json.loads(meta['signature']);checkpoint=json.loads(meta['checkpoint'])
   if signature!=interim['signature'] or end!=doc['cutoff_ms'] or checkpoint.get('t')!=end:raise ValueError('final checkpoint clock or signature differs')
   counts=legacy_boundary_check.assess(signature,checkpoint,end,time.time_ns()//1000000)
   if any(counts[k] for k in ('exposed_accounts','pending_accounts','halted_accounts','stale_accounts')):raise ValueError('final checkpoint is not flat')
  finally:db.close()
  after=observer();final=self.dbpath.stat(follow_symlinks=False)
  if before!=after or (final.st_dev,final.st_ino,final.st_nlink)!=(info.st_dev,info.st_ino,1):raise ValueError('retirement changed during authentication')
  self.expected_sha=expected_sha;self.service=before;self.database_identity=(info.st_dev,info.st_ino);self.source_hashes=current_sources;self.signature_sha=doc['signature_sha256'];self.checkpoint_sha=doc['checkpoint_sha256'];self.cutoff=doc['cutoff_ms']
  if not self.fast():raise ValueError('exclusive ownership is not established')
 def fast(self):
  try:
   raw,identity=receipt_bytes(self.receipt)
   return identity==self.receipt_identity and hashlib.sha256(raw).hexdigest()==self.expected_sha and self.lock_check() is True
  except (OSError,ValueError,TypeError,AttributeError):return False
 def slow(self):
  try:
   info=self.dbpath.stat(follow_symlinks=False)
   if not (self.fast() and self.observer()==self.service and stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and (info.st_dev,info.st_ino,info.st_nlink)==(*self.database_identity,1) and all(not p.is_symlink() and p.resolve()==p and p.is_file() for p in self.source_paths) and {p.name:sha(p) for p in self.source_paths}==self.source_hashes):return False
   db=sqlite3.connect(self.dbpath.as_uri()+'?mode=ro',uri=True,timeout=.25)
   try:
    db.execute('PRAGMA query_only=ON');db.execute('BEGIN');meta=dict(db.execute("SELECT k,v FROM meta WHERE k IN ('signature','checkpoint')"));end=db.execute('SELECT max(t) FROM grid').fetchone()[0]
    return set(meta)=={'signature','checkpoint'} and end==self.cutoff and hashlib.sha256(meta['signature'].encode()).hexdigest()==self.signature_sha and hashlib.sha256(meta['checkpoint'].encode()).hexdigest()==self.checkpoint_sha
   finally:db.close()
  except (OSError,ValueError,TypeError,AttributeError,RuntimeError,sqlite3.Error,subprocess.SubprocessError):return False

class LifecycleCore:
 """Heartbeat bootstrap policy shared by production and isolated fixtures."""
 def __init__(self,evidence,panel,identity,*,standby_check=None,bootstrap_seconds=8,monotonic=time.monotonic):
  if type(bootstrap_seconds) not in (int,float) or not 0<bootstrap_seconds<=8:raise ValueError('invalid bootstrap window')
  self.evidence=evidence;self.panel=Path(panel).absolute();self.identity=identity;self.standby_check=standby_check;self.monotonic=monotonic;self.started=monotonic();self.bootstrap_seconds=float(bootstrap_seconds);self.seen=False;self.pid=os.getpid()
  info=identity(self.pid)
  if not isinstance(info,dict) or info.get('pid')!=self.pid or type(info.get('ticks')) is not int:raise ValueError('worker process identity unavailable')
  self.ticks=info['ticks']
  if not self.assert_owner() or not self.evidence.slow():raise ValueError('retirement or ownership is unverified')
 def assert_owner(self):
  try:
   info=self.identity(self.pid)
   return os.getpid()==self.pid and isinstance(info,dict) and info.get('pid')==self.pid and info.get('ticks')==self.ticks and info.get('state') in ('R','S','D','I') and self.evidence.fast() is True
  except (OSError,ValueError,TypeError,AttributeError):return False
 def observe(self,sample):
  try:
   owned=self.assert_owner();retired=owned and self.evidence.slow() is True;fresh=heartbeat(self.panel,self.pid,self.ticks,self.identity)
   if fresh:self.seen=True
   no_panel=not self.panel.exists() and not self.panel.is_symlink()
   standby=not no_panel and not self.panel.is_symlink() and not self.seen and self.standby_check is not None and self.standby_check(self.panel,self.pid,self.ticks) is True
   boot=retired and not self.seen and (no_panel or standby) and 0<=self.monotonic()-self.started<=self.bootstrap_seconds
   return {'phase':'bootstrapping' if boot else 'after_retirement','retirement_verified':bool(retired),'ownership_verified':bool(owned),'successor_heartbeat_fresh':bool(fresh)}
  except (OSError,ValueError,TypeError,AttributeError,RuntimeError):return {'phase':'after_retirement','retirement_verified':False,'ownership_verified':False,'successor_heartbeat_fresh':False}

class ProductionLifecycle(LifecycleCore):
 """Actual-source observer, not an authorization or launcher."""
 scope='production_unenabled'
 def __init__(self,folder,lease,receipt,expected_sha,interim_dir,*,panel_folder=None):
  project=ROOT.parent.parent;legacy=ROOT.parent/'gate_moe_forward';base=project/'thesis_evidence/gate_forward_original18';folder=Path(folder).absolute();receipt=Path(receipt).absolute()
  if project!=Path.home()/'TradingUni' or folder.parent!=ROOT/'production' or folder.resolve()!=folder or folder.is_symlink() or folder.stat().st_uid!=os.getuid() or folder.stat().st_mode&0o077 or receipt.parent!=base or base.resolve()!=base or base.is_symlink() or base.stat().st_uid!=os.getuid() or base.stat().st_mode&0o077 or Path(lease.path).absolute()!=legacy/'paper_state/writer.lock':raise ValueError('unsafe production lifecycle scope')
  interim=verified_interim(base,interim_dir);sources=[legacy/x for x in ('statement.py','account.py','monitor.py')]
  evidence=RetirementEvidence(lease,legacy/'paper_state/paper.sqlite3',receipt,expected_sha,interim,sources,lambda:service_identity.observe_original_retired(project,lease))
  def standby(panel,pid,ticks):
   return standby_panel_matches(panel,ROOT/'production/standby_supervisor.json',folder,pid,ticks,guard4b.identity)
  panel_folder=folder if panel_folder is None else Path(panel_folder).absolute()
  if panel_folder!=folder and (panel_folder.parent!=folder/'panels' or panel_folder.resolve()!=panel_folder or panel_folder.is_symlink() or panel_folder.stat().st_uid!=os.getuid() or panel_folder.stat().st_mode&0o077):raise ValueError('unsafe successor panel generation')
  super().__init__(evidence,panel_folder/'panel.json',guard4b.identity,standby_check=standby if panel_folder==folder else None)
