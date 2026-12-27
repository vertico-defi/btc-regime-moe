"""Isolated synthetic/pilot journal. Production creation remains disabled."""
import fcntl,json,os,sqlite3,time,uuid,zlib
from decimal import Decimal
from pathlib import Path
from account import Account
ROOT=Path(__file__).resolve().parents[1]
def encode(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
class Journal:
 def __init__(self,folder,signature,scope):
  folder=Path(folder).absolute();base=(ROOT/'tmp/synthetic') if scope=='synthetic' else (ROOT/'pilot') if scope=='pilot' else None
  if base is None or folder==base or base not in folder.parents or folder.resolve()!=folder:raise ValueError('unsafe journal scope')
  os.umask(0o077);folder.mkdir(mode=0o700,parents=True,exist_ok=True);self.folder=folder;self.lock=(folder/'writer.lock').open('a+')
  try:
   fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB);self.db=sqlite3.connect(folder/'paper.sqlite3');self.db.executescript('''PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL;
   CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v BLOB NOT NULL);
   CREATE TABLE IF NOT EXISTS ticks(t INTEGER PRIMARY KEY,exchange_ms INTEGER,receive_ms INTEGER,book_id TEXT,bid TEXT,bid_size TEXT,ask TEXT,ask_size TEXT);
   CREATE TABLE IF NOT EXISTS decisions(t INTEGER PRIMARY KEY,payload BLOB NOT NULL);
   CREATE TABLE IF NOT EXISTS events(t INTEGER NOT NULL,account TEXT NOT NULL,ordinal INTEGER NOT NULL,payload BLOB NOT NULL,PRIMARY KEY(t,account,ordinal));
   CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY,started_ms INTEGER NOT NULL,previous_checkpoint INTEGER,first_slot INTEGER,ended_ms INTEGER,final_checkpoint INTEGER,clean INTEGER);
   CREATE TABLE IF NOT EXISTS daily_marks(t INTEGER NOT NULL,account TEXT NOT NULL,equity REAL,cash REAL NOT NULL,turnover INTEGER NOT NULL,trades INTEGER NOT NULL,max_drawdown REAL NOT NULL,quote_valid INTEGER NOT NULL,PRIMARY KEY(t,account));''')
   tick_types={row[1]:row[2].upper() for row in self.db.execute('PRAGMA table_info(ticks)')}
   if tick_types.get('book_id')!='TEXT':raise ValueError('incompatible journal schema: book identity must be lossless text')
   if self.db.execute('PRAGMA quick_check').fetchone()[0]!='ok':raise ValueError('journal integrity')
   previous=self.get('signature');current=encode({'scope':scope,'signature':signature})
   if previous is not None and previous!=current:raise ValueError('journal signature mismatch')
   if previous is None:self.set('signature',current);self.db.commit()
   raw=self.get('checkpoint');self.restored=json.loads(zlib.decompress(raw)) if raw is not None else None;last=self.db.execute('SELECT max(t) FROM ticks').fetchone()[0]
   if last!=(self.restored or {}).get('timestamp_ms'):raise ValueError('journal checkpoint clock mismatch')
   self.last=last;self.session_id=None;self.session_first_pending=False
  except BaseException:
   if hasattr(self,'db'):self.db.close()
   self.lock.close();raise
 def get(self,key):
  row=self.db.execute('SELECT v FROM meta WHERE k=?',(key,)).fetchone();return None if row is None else row[0]
 def set(self,key,value):self.db.execute('INSERT OR REPLACE INTO meta VALUES (?,?)',(key,value))
 def start_session(self):
  if self.session_id is not None or self.db.in_transaction:raise ValueError('session already active or uncommitted')
  sid=uuid.uuid4().hex;self.db.execute('INSERT INTO sessions(id,started_ms,previous_checkpoint) VALUES(?,?,?)',(sid,time.time_ns()//1000000,self.last));self.db.commit();self.session_id=sid;self.session_first_pending=True;return sid
 def end_session(self,clean):
  if self.session_id is None or self.db.in_transaction or type(clean) is not bool:raise ValueError('session is absent or uncommitted')
  self.db.execute('UPDATE sessions SET ended_ms=?,final_checkpoint=?,clean=? WHERE id=?',(time.time_ns()//1000000,self.last,int(clean),self.session_id));self.db.commit();self.session_id=None;self.session_first_pending=False
 def record(self,t,quote,action,events,snapshot,flush=False):
  if type(t) is not int or t%100 or (self.last is not None and t<=self.last) or (snapshot is not None and snapshot['timestamp_ms']!=t) or (flush and snapshot is None):raise ValueError('journal clock')
  q=quote or {};book_id=q.get('id');self.db.execute('INSERT INTO ticks VALUES(?,?,?,?,?,?,?,?)',(t,q.get('exchange_ms'),q.get('receive_ms'),None if book_id is None else str(book_id),q.get('bid'),q.get('bid_size'),q.get('ask'),q.get('ask_size')))
  if self.session_first_pending:self.db.execute('UPDATE sessions SET first_slot=? WHERE id=?',(t,self.session_id));self.session_first_pending=False
  if action is not None:self.db.execute('INSERT INTO decisions VALUES(?,?)',(t,zlib.compress(encode(action),6)))
  if t%86400000==0:
   if snapshot is None:raise ValueError('midnight requires an atomic account checkpoint')
   mid=None if not quote else str((Decimal(quote['bid'])+Decimal(quote['ask']))/2)
   for key,state in snapshot['accounts'].items():
    a=Account.from_dict(state);view=a.snapshot(mid);self.db.execute('INSERT INTO daily_marks VALUES(?,?,?,?,?,?,?,?)',(t,key,view['equity'],view['cash'],view['turnover'],view['trades'],view['max_drawdown'],int(mid is not None)))
  ordinal={}
  for event in events:
   key=event['account'];n=ordinal.get(key,0);ordinal[key]=n+1;self.db.execute('INSERT INTO events VALUES(?,?,?,?)',(t,key,n,zlib.compress(encode(event),6)))
  self.last=t
  if flush:self.flush(snapshot)
 def flush(self,snapshot):
  if self.last!=snapshot['timestamp_ms']:raise ValueError('checkpoint clock mismatch')
  self.set('checkpoint',zlib.compress(encode(snapshot),6));self.db.commit()
 def close(self):
  try:self.db.close()
  finally:self.lock.close()
