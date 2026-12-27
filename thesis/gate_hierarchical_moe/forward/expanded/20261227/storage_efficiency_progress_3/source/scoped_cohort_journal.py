"""Cohort journal with distinct synthetic and fail-closed production scopes."""
import fcntl,json,os,sqlite3,zlib
from pathlib import Path
from cohort_journal import CohortJournal,expand
from journal import encode
ROOT=Path(__file__).resolve().parents[1]

class ScopedCohortJournal(CohortJournal):
 def __init__(self,folder,signature,scope):
  folder=Path(folder).absolute();base=ROOT/'tmp/synthetic' if scope=='synthetic' else ROOT/'runtime' if scope=='production' else None
  if base is None or base not in folder.parents or folder.resolve()!=folder or folder==base:raise ValueError('unsafe scoped journal path')
  self.production_plan=None
  if scope=='production':
   if folder.parent!=base:raise ValueError('production cohort must be a direct child')
   from production_plan import check,sha
   pilot=signature['pilot_folder'];current=check(pilot);plan=folder/'production_plan.json'
   if plan.is_symlink() or not plan.is_file() or sha(plan)!=signature['production_plan_sha256'] or json.loads(plan.read_text())!=current or signature['roster']!=current['roster']:raise ValueError('production plan mismatch')
   self.production_plan=current
  os.umask(0o077);folder.mkdir(mode=0o700,parents=True,exist_ok=True);self.folder=folder;lock_fd=os.open(folder/'writer.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600);self.lock=os.fdopen(lock_fd,'a+')
  try:
   fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   if (folder/'paper.sqlite3').is_symlink():raise ValueError('unsafe scoped database')
   self.db=sqlite3.connect(folder/'paper.sqlite3');self.db.executescript('''PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL;
   CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v BLOB NOT NULL);
   CREATE TABLE IF NOT EXISTS ticks(t INTEGER PRIMARY KEY,exchange_ms INTEGER,receive_ms INTEGER,book_id TEXT,bid TEXT,bid_size TEXT,ask TEXT,ask_size TEXT);
   CREATE TABLE IF NOT EXISTS decisions(t INTEGER PRIMARY KEY,payload BLOB NOT NULL);
   CREATE TABLE IF NOT EXISTS events(t INTEGER NOT NULL,account TEXT NOT NULL,ordinal INTEGER NOT NULL,payload BLOB NOT NULL,PRIMARY KEY(t,account,ordinal));
   CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,started_ms INTEGER NOT NULL,previous_checkpoint INTEGER,first_slot INTEGER,ended_ms INTEGER,final_checkpoint INTEGER,clean INTEGER);
   CREATE TABLE IF NOT EXISTS daily_marks(t INTEGER NOT NULL,account TEXT NOT NULL,equity REAL,cash REAL NOT NULL,turnover INTEGER NOT NULL,trades INTEGER NOT NULL,max_drawdown REAL NOT NULL,quote_valid INTEGER NOT NULL,PRIMARY KEY(t,account));
   CREATE TABLE IF NOT EXISTS cohort_plans(id TEXT PRIMARY KEY,digest TEXT NOT NULL,payload BLOB NOT NULL);''')
   tick_types={row[1]:row[2].upper() for row in self.db.execute('PRAGMA table_info(ticks)')}
   if tick_types.get('book_id')!='TEXT' or self.db.execute('PRAGMA quick_check').fetchone()[0]!='ok':raise ValueError('scoped journal schema or integrity')
   old=self.get('signature');current=encode({'scope':scope,'signature':signature})
   if old is not None and old!=current:raise ValueError('scoped journal signature mismatch')
   if old is None:self.set('signature',current);self.db.commit()
   raw=self.get('checkpoint');self.restored=json.loads(zlib.decompress(raw)) if raw is not None else None;last=self.db.execute('SELECT max(t) FROM ticks').fetchone()[0]
   if last!=(self.restored or {}).get('timestamp_ms'):raise ValueError('scoped journal checkpoint clock mismatch')
   self.last=last;self.session_id=None;self.session_first_pending=False;self.restored_cohorts=None if self.restored is None else expand(self.restored);self.scope=scope
  except BaseException:
   if hasattr(self,'db'):self.db.close()
   self.lock.close();raise
 def record_arm(self,state,plan):
  if self.scope=='production':
   from production_plan import sha
   if plan['cohort_id']!=self.folder.name or plan['roster']!=self.production_plan['roster'] or plan['verification_sha256']!=sha(self.folder/'production_plan.json'):raise ValueError('no verified enrollment certificate for this cohort')
  return super().record_arm(state,plan)
