"""Read-only standby ownership and empty-journal check; no transition authority."""
import hashlib,json,os,sqlite3,stat,time,zlib
from pathlib import Path
import service_identity
ROOT=Path(__file__).resolve().parents[1]
ROSTER=('VOL','NET','FIX','GATE','REG')

def _read_private(path):
 if path.is_symlink() or not path.is_file():raise ValueError('missing or unsafe metadata file')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
 with os.fdopen(fd,'rb') as f:
  st=os.fstat(f.fileno())
  if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1 or st.st_mode&0o077:raise ValueError('unsafe metadata identity')
  return f.read(1024*1024)

def _check(base,state,panel,identity,lockcheck,now_ms,expected_args,expected_cwd):
 base=Path(base).absolute();folder=Path(state.get('folder','')).absolute();pid=state.get('worker_pid');ticks=state.get('worker_start_ticks')
 if base.resolve()!=base or base.is_symlink() or base.stat().st_uid!=os.getuid() or base.stat().st_mode&0o077 or folder.parent!=base or folder.resolve()!=folder or folder.is_symlink() or folder.stat().st_uid!=os.getuid() or folder.stat().st_mode&0o077:raise ValueError('unsafe standby scope')
 if state.get('status')!='data_only_standby_running' or type(pid) is not int or pid<=0 or type(ticks) is not int or ticks<0 or type(now_ms) is not int:raise ValueError('invalid standby supervisor identity')
 def process():
  info=identity(pid)
  if not isinstance(info,dict) or info.get('pid')!=pid or info.get('ticks')!=ticks or info.get('uid')!=os.getuid() or info.get('state') not in ('R','S','D','I') or info.get('cwd')!=str(expected_cwd) or info.get('args')!=list(expected_args):raise ValueError('standby process identity differs')
  return info
 first=process();lock=base/'single_writer.lock'
 if lockcheck(lock,pid) is not True:raise ValueError('standby writer lock not confirmed')
 last=panel.get('last_slot_ms')
 if panel.get('scope')!='DATA-ONLY STANDBY' or panel.get('running') is not True or panel.get('writer_pid')!=pid or type(panel.get('accounts')) is not int or panel['accounts']!=0 or type(last) is not int or not 0<=now_ms-last<=3000:raise ValueError('standby panel identity or freshness differs')
 generation_raw=_read_private(base/'generation.json');generation=json.loads(generation_raw)
 if set(generation)!={'folder','signature_sha256'} or generation['folder']!=folder.name:raise ValueError('standby generation differs')
 dbpath=folder/'paper.sqlite3'
 if dbpath.resolve()!=dbpath or dbpath.is_symlink():raise ValueError('unsafe standby journal')
 st=dbpath.stat(follow_symlinks=False)
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1 or st.st_mode&0o077:raise ValueError('unsafe standby journal identity')
 db=sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True,timeout=2)
 try:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN');meta=dict(db.execute("SELECT k,v FROM meta WHERE k IN ('signature','checkpoint')"))
  if set(meta)!={'signature','checkpoint'}:raise ValueError('standby checkpoint missing')
  signature=json.loads(meta['signature']);inner=signature.get('signature')
  if signature.get('scope')!='production' or not isinstance(inner,dict) or inner.get('schema')!='five_production_v1' or tuple(inner.get('roster',()))!=ROSTER:raise ValueError('standby signature differs')
  canonical=json.dumps(inner,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
  if hashlib.sha256(canonical).hexdigest()!=generation['signature_sha256']:raise ValueError('standby signature fingerprint differs')
  decoder=zlib.decompressobj();raw=decoder.decompress(meta['checkpoint'],4*1024*1024+1)
  if len(raw)>4*1024*1024 or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:raise ValueError('invalid checkpoint encoding')
  checkpoint=json.loads(raw);committed=db.execute('SELECT max(t) FROM ticks').fetchone()[0]
  if checkpoint.get('kind')!='cohort_v1' or checkpoint.get('timestamp_ms')!=committed or type(committed) is not int or abs(now_ms-committed)>3000 or abs(last-committed)>2000 or checkpoint.get('faulted') is not False or type(checkpoint.get('decisions')) is not int or checkpoint['decisions']!=0 or checkpoint.get('accounts')!={} or checkpoint.get('cohort_index')!={} or checkpoint.get('pending_cohorts')!={}:raise ValueError('standby checkpoint is not fresh and empty')
  counts={name:db.execute('SELECT count(*) FROM '+name).fetchone()[0] for name in ('decisions','events','cohort_plans')}
  if any(counts.values()):raise ValueError('standby journal contains enrollment or trading records')
 finally:db.close()
 second=process();end=dbpath.stat(follow_symlinks=False)
 if any(first[k]!=second[k] for k in ('pid','ticks','uid','cwd','args')) or lockcheck(lock,pid) is not True or (st.st_dev,st.st_ino,st.st_nlink)!=(end.st_dev,end.st_ino,end.st_nlink) or _read_private(base/'generation.json')!=generation_raw:raise ValueError('standby identity changed during observation')
 return {'status':'standby_empty_journal_and_lock_verified_only','worker_pid':pid,'worker_start_ticks':ticks,'committed_slot_ms':committed,'counts':counts,'limitations':['Read-only metadata check; not warm-up, handover, publisher, or production authorization.','A subsequent state change requires a fresh check.']}

def inspect(state,panel):
 folder=Path(state.get('folder','')).absolute();base=ROOT/'production';py=ROOT.parent/'macrohft_benchmark/.venv311/bin/python';args=(str(py),'-I','-B',str(ROOT/'src/standby_entry.py'),'--folder',str(folder))
 return _check(base,state,panel,service_identity.proc_identity,service_identity.owner_is_held,time.time_ns()//1000000,args,ROOT)
