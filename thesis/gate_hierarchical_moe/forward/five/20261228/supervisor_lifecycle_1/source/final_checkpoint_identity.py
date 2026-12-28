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

def _capture(dbpath,destination,expected_ms,observe,source_paths,*,expected_signature=None,expected_sources=None,interim_binding=None):
 dbpath=Path(dbpath).absolute();destination=Path(destination).absolute()
 if type(expected_ms) is not int or expected_ms<0 or expected_ms%100:raise ValueError('invalid expected final checkpoint')
 if dbpath.resolve()!=dbpath or dbpath.is_symlink() or destination.exists() or destination.is_symlink():raise ValueError('unsafe journal or existing receipt')
 first=observe()
 if first.get('status')!='inactive_service_and_exclusive_lock_verified_only':raise ValueError('retirement and lease observation required')
 original=dbpath.stat(follow_symlinks=False)
 if not stat.S_ISREG(original.st_mode) or original.st_uid!=os.getuid() or original.st_nlink!=1:raise ValueError('unsafe journal identity')
 source_hashes={p.name:sha(p) for p in source_paths}
 if len(source_hashes)!=len(source_paths):raise ValueError('ambiguous source identity')
 if expected_sources is not None and source_hashes!=expected_sources:raise ValueError('original source differs from interim evidence')
 connection=sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True,timeout=5)
 try:
  connection.execute('PRAGMA query_only=ON');connection.execute('BEGIN')
  meta=dict(connection.execute("SELECT k,v FROM meta WHERE k IN ('signature','checkpoint')"))
  if set(meta)!={'signature','checkpoint'}:raise ValueError('missing final checkpoint metadata')
  latest=connection.execute('SELECT max(t) FROM grid').fetchone()[0]
  signature=json.loads(meta['signature']);checkpoint=json.loads(meta['checkpoint'])
  if expected_signature is not None and signature!=expected_signature:raise ValueError('original signature differs from interim evidence')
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
 if interim_binding is not None:
  if set(interim_binding)!={'cutoff_ms','snapshot_sha256','manifest_sha256'} or type(interim_binding['cutoff_ms']) is not int or any(not isinstance(interim_binding[k],str) or len(interim_binding[k])!=64 or any(c not in '0123456789abcdef' for c in interim_binding[k]) for k in ('snapshot_sha256','manifest_sha256')):raise ValueError('invalid interim evidence binding')
  result['interim_binding']=dict(interim_binding)
 fd=os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as stream:json.dump(result,stream,sort_keys=True,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
 return result

def verified_interim(base,interim_dir):
 base=Path(base).absolute();interim_dir=Path(interim_dir).absolute()
 if interim_dir.parent!=base or interim_dir.resolve()!=interim_dir or interim_dir.is_symlink():raise ValueError('unsafe interim evidence directory')
 check=interim_dir/'INTERIM_V2_VERIFICATION.json';manifest_path=interim_dir/'V2_MANIFEST.json';snapshot_path=interim_dir/'committed_snapshot.json'
 if any(p.is_symlink() or not p.is_file() for p in (check,manifest_path,snapshot_path)):raise ValueError('missing interim verification evidence')
 verification=json.loads(check.read_text());manifest=json.loads(manifest_path.read_text())
 if verification.get('status')!='pass_interim_v2_with_disclosed_drawdown_limit' or verification.get('accounts')!=18 or verification.get('manifest_sha256')!=sha(manifest_path) or verification.get('snapshot_sha256')!=sha(snapshot_path):raise ValueError('interim verification binding differs')
 if not isinstance(manifest,dict) or 'committed_snapshot.json' not in manifest:raise ValueError('invalid interim manifest')
 for name,digest in manifest.items():
  if not isinstance(name,str) or Path(name).name!=name or not isinstance(digest,str):raise ValueError('unsafe interim manifest member')
  path=interim_dir/name
  if path.is_symlink() or not path.is_file() or sha(path)!=digest:raise ValueError('interim evidence hash mismatch')
 snapshot=json.loads(snapshot_path.read_text())
 if snapshot.get('kind')!='interim_not_final' or not isinstance(snapshot.get('signature'),dict) or not isinstance(snapshot.get('source_code_sha256'),dict) or type(snapshot.get('checkpoint',{}).get('t')) is not int:raise ValueError('invalid interim snapshot')
 return {'signature':snapshot['signature'],'source_sha256':snapshot['source_code_sha256'],'cutoff_ms':snapshot['checkpoint']['t'],'snapshot_sha256':sha(snapshot_path),'manifest_sha256':sha(manifest_path)}

def capture_original(lease,expected_ms,destination,interim_dir):
 """Production entry; only a caller holding the actual original lease can pass."""
 project=ROOT.parent.parent;legacy=ROOT.parent/'gate_moe_forward';base=project/'thesis_evidence/gate_forward_original18'
 destination=Path(destination).absolute()
 if project!=Path.home()/'TradingUni' or destination.parent!=base or base.resolve()!=base or base.is_symlink() or base.stat().st_uid!=os.getuid():raise ValueError('unsafe final evidence destination')
 if Path(lease.path).absolute()!=legacy/'paper_state/writer.lock':raise ValueError('original writer lease required')
 budget=evaluate()
 if budget.get('status')!='pilot_preflight_pass_pending_independent_review' or not all(budget.get('checks',{}).values()) or shutil.disk_usage(ROOT).free<budget['required_free_bytes']+64*1024**2:raise ValueError('protected storage allowance unavailable')
 interim=verified_interim(base,interim_dir)
 if type(expected_ms) is not int or expected_ms<interim['cutoff_ms']:raise ValueError('final cutoff predates verified interim')
 sources=[legacy/x for x in ('statement.py','account.py','monitor.py')]
 binding={k:interim[k] for k in ('cutoff_ms','snapshot_sha256','manifest_sha256')}
 return _capture(legacy/'paper_state/paper.sqlite3',destination,expected_ms,lambda:service_identity.observe_original_retired(project,lease),sources,expected_signature=interim['signature'],expected_sources=interim['source_sha256'],interim_binding=binding)
