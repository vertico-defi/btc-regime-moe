"""Isolated synthetic/pilot journal. Production creation remains disabled."""
import fcntl,json,os,sqlite3,zlib
from pathlib import Path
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
   CREATE TABLE IF NOT EXISTS ticks(t INTEGER PRIMARY KEY,exchange_ms INTEGER,receive_ms INTEGER,book_id INTEGER,bid TEXT,bid_size TEXT,ask TEXT,ask_size TEXT);
   CREATE TABLE IF NOT EXISTS decisions(t INTEGER PRIMARY KEY,payload BLOB NOT NULL);
   CREATE TABLE IF NOT EXISTS events(t INTEGER NOT NULL,account TEXT NOT NULL,ordinal INTEGER NOT NULL,payload BLOB NOT NULL,PRIMARY KEY(t,account,ordinal));''')
   if self.db.execute('PRAGMA quick_check').fetchone()[0]!='ok':raise ValueError('journal integrity')
   previous=self.get('signature');current=encode({'scope':scope,'signature':signature})
   if previous is not None and previous!=current:raise ValueError('journal signature mismatch')
   if previous is None:self.set('signature',current);self.db.commit()
   raw=self.get('checkpoint');self.restored=json.loads(zlib.decompress(raw)) if raw is not None else None;last=self.db.execute('SELECT max(t) FROM ticks').fetchone()[0]
   if last!=(self.restored or {}).get('timestamp_ms'):raise ValueError('journal checkpoint clock mismatch')
   self.last=last
  except BaseException:
   if hasattr(self,'db'):self.db.close()
   self.lock.close();raise
 def get(self,key):
  row=self.db.execute('SELECT v FROM meta WHERE k=?',(key,)).fetchone();return None if row is None else row[0]
 def set(self,key,value):self.db.execute('INSERT OR REPLACE INTO meta VALUES (?,?)',(key,value))
 def record(self,t,quote,action,events,snapshot,flush=False):
  if type(t) is not int or t%100 or (self.last is not None and t<=self.last) or (snapshot is not None and snapshot['timestamp_ms']!=t) or (flush and snapshot is None):raise ValueError('journal clock')
  q=quote or {};self.db.execute('INSERT INTO ticks VALUES(?,?,?,?,?,?,?,?)',(t,q.get('exchange_ms'),q.get('receive_ms'),q.get('id'),q.get('bid'),q.get('bid_size'),q.get('ask'),q.get('ask_size')))
  if action is not None:self.db.execute('INSERT INTO decisions VALUES(?,?)',(t,zlib.compress(encode(action),6)))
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
