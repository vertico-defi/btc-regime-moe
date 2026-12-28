"""Capture a compact final-checkpoint identity after verified retirement.

This never stops a service, creates a retirement proof, or produces the final
thesis report. Production use requires the actual inactive original unit, a
disabled unit file and the caller's held original writer lease.
"""
import hashlib,json,os,shutil,sqlite3,stat,time
from pathlib import Path
import legacy_boundary_check as boundary
import service_identity
from five_pilot_plan import evaluate

ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def _capture(dbpath,destination,expected_ms,observe,source_paths):
 dbpath=Path(dbpath).absolute();destination=Path(destination).absolute()
 if type(expected_ms) is not int or expected_ms<0 or expected_ms%100:raise ValueError('invalid expected final checkpoint')
 if dbpath.resolve()!=dbpath or dbpath.is_symlink() or destination.exists() or destination.is_symlink():raise ValueError('unsafe journal or existing receipt')
 first=observe()
 if first.get('status')!='inactive_service_and_exclusive_lock_verified_only':raise ValueError('retirement and lease observation required')
 original=dbpath.stat(follow_symlinks=False)
 if not stat.S_ISREG(original.st_mode) or original.st_uid!=os.getuid() or original.st_nlink!=1:raise ValueError('unsafe journal identity')
 source_hashes={p.name:sha(p) for p in source_paths}
 if len(source_hashes)!=len(source_paths):raise ValueError('ambiguous source identity')
 connection=sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True,timeout=5)
 try:
  connection.execute('PRAGMA query_only=ON');connection.execute('BEGIN')
  meta=dict(connection.execute("SELECT k,v FROM meta WHERE k IN ('signature','checkpoint')"))
  if set(meta)!={'signature','checkpoint'}:raise ValueError('missing final checkpoint metadata')
  latest=connection.execute('SELECT max(t) FROM grid').fetchone()[0]
  signature=json.loads(meta['signature']);checkpoint=json.loads(meta['checkpoint'])
  if latest!=expected_ms or checkpoint.get('t')!=expected_ms:raise ValueError('final checkpoint differs from expected cutoff')
  assessment=boundary.assess(signature,checkpoint,latest,time.time_ns()//1000000)
  if any(assessment[k] for k in ('exposed_accounts','pending_accounts','halted_accounts','stale_accounts')):raise ValueError('final checkpoint is not flat and current')
  last=observe()
  if first!=last:raise ValueError('service or lease identity changed during capture')
  final=dbpath.stat(follow_symlinks=False)
  if (original.st_dev,original.st_ino,original.st_nlink)!=(final.st_dev,final.st_ino,final.st_nlink):raise ValueError('journal identity changed during capture')
  if source_hashes!={p.name:sha(p) for p in source_paths}:raise ValueError('source changed during capture')
 finally:connection.close()
 result={'status':'final_checkpoint_identity_only_not_retirement_proof','utc_ns':time.time_ns(),'cutoff_ms':expected_ms,'accounts':assessment['accounts'],'exposed_accounts':assessment['exposed_accounts'],'pending_accounts':assessment['pending_accounts'],'halted_accounts':assessment['halted_accounts'],'journal_device':original.st_dev,'journal_inode':original.st_ino,'signature_sha256':hashlib.sha256(meta['signature'].encode()).hexdigest(),'checkpoint_sha256':hashlib.sha256(meta['checkpoint'].encode()).hexdigest(),'source_sha256':source_hashes,'lease_owner_pid':first['owner_pid'],'limitations':['The full final report and reconciliation require separate verification.','This identity receipt neither authorizes nor proves the retirement procedure.']}
 fd=os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as stream:json.dump(result,stream,sort_keys=True,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
 return result

def capture_original(lease,expected_ms,destination):
 """Production entry; only a caller holding the actual original lease can pass."""
 project=ROOT.parent.parent;legacy=ROOT.parent/'gate_moe_forward';base=project/'thesis_evidence/gate_forward_original18'
 destination=Path(destination).absolute()
 if project!=Path.home()/'TradingUni' or destination.parent!=base or base.resolve()!=base or base.is_symlink() or base.stat().st_uid!=os.getuid():raise ValueError('unsafe final evidence destination')
 if Path(lease.path).absolute()!=legacy/'paper_state/writer.lock':raise ValueError('original writer lease required')
 budget=evaluate()
 if budget.get('status')!='pilot_preflight_pass_pending_independent_review' or not all(budget.get('checks',{}).values()) or shutil.disk_usage(ROOT).free<budget['required_free_bytes']+64*1024**2:raise ValueError('protected storage allowance unavailable')
 sources=[legacy/x for x in ('statement.py','account.py','monitor.py')]
 return _capture(legacy/'paper_state/paper.sqlite3',destination,expected_ms,lambda:service_identity.observe_original_retired(project,lease),sources)
