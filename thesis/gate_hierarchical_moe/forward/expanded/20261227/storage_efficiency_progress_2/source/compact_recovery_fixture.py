"""Synthetic-only compact cohort journal and deterministic recovery prototype.

This is not a production journal. It preserves 500 ms transaction commits and
replays committed observations after a 60-second full-state checkpoint.
"""
import fcntl,json,os,sqlite3,zlib
from decimal import Decimal
from pathlib import Path
from account import Account
from cohort_journal import account_id
from reference_roster import REFERENCE_SOURCE
from storage_codec import pack_market,unpack_market,pack_event,unpack_event,pack_decision_raw,unpack_decision
ROOT=Path(__file__).resolve().parents[1]
def encode(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
class CompactFixture:
 def __init__(self,folder,roster,initial=None):
  folder=Path(folder).absolute();base=ROOT/'tmp/synthetic'
  if base not in folder.parents or folder.resolve()!=folder or not roster or len(set(roster))!=len(roster):raise ValueError('unsafe synthetic fixture or roster')
  self.folder=folder;folder.mkdir(mode=0o700,parents=True,exist_ok=True);fd=os.open(folder/'writer.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600);self.lock=os.fdopen(fd,'a+')
  try:
   fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB);path=folder/'compact.sqlite3'
   if path.is_symlink():raise ValueError('unsafe synthetic store')
   self.db=sqlite3.connect(path);self.db.executescript('''PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL;
   CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v BLOB NOT NULL);
   CREATE TABLE IF NOT EXISTS models(id INTEGER PRIMARY KEY,identity TEXT UNIQUE NOT NULL);
   CREATE TABLE IF NOT EXISTS accounts(id INTEGER PRIMARY KEY,identity TEXT UNIQUE NOT NULL);
   CREATE TABLE IF NOT EXISTS gaps(start_t INTEGER PRIMARY KEY,end_t INTEGER NOT NULL,missing_slots INTEGER NOT NULL);
   CREATE UNIQUE INDEX IF NOT EXISTS gap_end_unique ON gaps(end_t);
   CREATE TABLE IF NOT EXISTS market_segments(start_t INTEGER PRIMARY KEY,end_t INTEGER,n INTEGER,payload BLOB NOT NULL);
   CREATE TABLE IF NOT EXISTS open_ticks(t INTEGER PRIMARY KEY,exchange_ms INTEGER,receive_ms INTEGER,book_id TEXT,bid TEXT,bid_size TEXT,ask TEXT,ask_size TEXT);
   CREATE TABLE IF NOT EXISTS decisions(t INTEGER PRIMARY KEY,payload BLOB NOT NULL);
   CREATE TABLE IF NOT EXISTS daily_marks(t INTEGER NOT NULL,account_id INTEGER NOT NULL,equity REAL,cash REAL NOT NULL,turnover INTEGER NOT NULL,trades INTEGER NOT NULL,max_drawdown REAL NOT NULL,quote_valid INTEGER NOT NULL,PRIMARY KEY(t,account_id)) WITHOUT ROWID;
   CREATE TABLE IF NOT EXISTS events(t INTEGER NOT NULL,account_id INTEGER NOT NULL,ordinal INTEGER NOT NULL,payload BLOB NOT NULL,PRIMARY KEY(t,account_id,ordinal)) WITHOUT ROWID;''')
   models=sorted(roster);self.ids={k:i+1 for i,k in enumerate(models)};self.names={v:k for k,v in self.ids.items()};self.account_ids={account_id('fixture',k):i+1 for i,k in enumerate(models)}
   signature=encode({'scope':'synthetic_compact_fixture_v1','roster':models});old=self.get('signature')
   if old is None:
    if initial is None:raise ValueError('initial state required')
    self.db.executemany('INSERT INTO models VALUES(?,?)',[(v,k) for k,v in self.ids.items()]);self.db.executemany('INSERT INTO accounts VALUES(?,?)',[(v,k) for k,v in self.account_ids.items()]);self.set('signature',signature);self.set('checkpoint',zlib.compress(encode(initial),6));self.set('cursor',encode(initial['timestamp_ms']));self.db.commit()
   elif old!=signature:raise ValueError('synthetic signature mismatch')
   if self.db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('synthetic compact journal integrity')
   if dict(self.db.execute('SELECT identity,id FROM models'))!=self.ids or dict(self.db.execute('SELECT identity,id FROM accounts'))!=self.account_ids:raise ValueError('synthetic identity dictionary mismatch')
   self.last=json.loads(self.get('cursor'));self.pending_since_commit=0;self.open_count=self.db.execute('SELECT count(*) FROM open_ticks').fetchone()[0]
   max_open=self.db.execute('SELECT max(t) FROM open_ticks').fetchone()[0];max_segment=self.db.execute('SELECT max(end_t) FROM market_segments').fetchone()[0];latest=max((v for v in (max_open,max_segment) if v is not None),default=None)
   if latest!=self.last:raise ValueError('synthetic compact cursor mismatch')
  except BaseException:
   if hasattr(self,'db'):self.db.close()
   self.lock.close();raise
 def get(self,k):
  row=self.db.execute('SELECT v FROM meta WHERE k=?',(k,)).fetchone();return None if row is None else row[0]
 def set(self,k,v):self.db.execute('INSERT OR REPLACE INTO meta VALUES (?,?)',(k,v))
 def record(self,t,quote,action,events,state):
  if type(t) is not int or t%100 or (self.last is not None and t<=self.last) or (state is not None and state['timestamp_ms']!=t) or ((t%60000==59900 or t%86400000==0) and state is None):raise ValueError('synthetic compact clock or checkpoint')
  if self.last is not None and t>self.last+100:self.db.execute('INSERT INTO gaps VALUES(?,?,?)',(self.last+100,t,(t-self.last)//100-1))
  q=quote or {};book=q.get('id');row=(t,q.get('exchange_ms'),q.get('receive_ms'),None if book is None else str(book),q.get('bid'),q.get('bid_size'),q.get('ask'),q.get('ask_size'));self.db.execute('INSERT INTO open_ticks VALUES (?,?,?,?,?,?,?,?)',row)
  if action is not None:self.db.execute('INSERT INTO decisions VALUES (?,?)',(t,pack_decision_raw(encode(action),self.ids,REFERENCE_SOURCE)))
  if t%86400000==0:
   mid=None if not quote else str((Decimal(quote['bid'])+Decimal(quote['ask']))/2)
   for cid,c in state['cohorts'].items():
    for policy,saved in c['accounts'].items():
     account=Account.from_dict(saved);view=account.snapshot(mid);self.db.execute('INSERT INTO daily_marks VALUES(?,?,?,?,?,?,?,?)',(t,self.account_ids[account_id(cid,policy)],view['equity'],view['cash'],view['turnover'],view['trades'],view['max_drawdown'],int(mid is not None)))
  ordinal={}
  for event in events:
   item=dict(event);cid=item['cohort'];policy=item['account'];key=account_id(cid,policy);item['policy']=policy;item['account']=key;n=ordinal.get(key,0);ordinal[key]=n+1;self.db.execute('INSERT INTO events VALUES(?,?,?,?)',(t,self.account_ids[key],n,pack_event(zlib.compress(encode(item),6),key)))
  self.last=t;self.pending_since_commit+=1;self.open_count+=1
  if self.open_count>=1000:
   rows=[tuple(x) for x in self.db.execute('SELECT * FROM open_ticks ORDER BY t')];packed=pack_market(rows)
   if unpack_market(packed)!=rows:raise ValueError('synthetic market block mismatch')
   self.db.execute('INSERT INTO market_segments VALUES (?,?,?,?)',(rows[0][0],rows[-1][0],len(rows),packed));self.db.execute('DELETE FROM open_ticks');self.open_count=0
  if t%60000==59900:self.set('checkpoint',zlib.compress(encode(state),6))
  if self.pending_since_commit>=5:self.set('cursor',encode(t));self.db.commit();self.pending_since_commit=0
 def flush(self):
  if self.last is not None:self.set('cursor',encode(self.last));self.db.commit();self.pending_since_commit=0
 def recover(self):
  state=json.loads(zlib.decompress(self.get('checkpoint')));checkpoint=state['timestamp_ms'];start=-1 if checkpoint is None else checkpoint;cursor=self.last
  if cursor is None:return state
  decisions={t:json.loads(unpack_decision(blob,self.names)) for t,blob in self.db.execute('SELECT t,payload FROM decisions WHERE t>? AND t<=? ORDER BY t',(start,cursor))};stored={}
  gaps={end:(begin,n) for begin,end,n in self.db.execute('SELECT start_t,end_t,missing_slots FROM gaps WHERE end_t>? AND end_t<=?',(start,cursor))}
  for t,key,n,payload in self.db.execute('SELECT e.t,a.identity,e.ordinal,e.payload FROM events e JOIN accounts a ON a.id=e.account_id WHERE e.t>? AND e.t<=? ORDER BY e.t,a.identity,e.ordinal',(start,cursor)):
   stored[(t,key,n)]=json.loads(unpack_event(payload,key))
  cohorts={cid:{'roster':list(c['roster']),'t0':c['t0'],'accounts':{k:Account.from_dict(v) for k,v in c['accounts'].items()}} for cid,c in state['cohorts'].items()};pending={k:list(v) for k,v in state['pending'].items()};last=checkpoint;actual={}
  def rows():
   for first,end,n,payload in self.db.execute('SELECT start_t,end_t,n,payload FROM market_segments WHERE end_t>? ORDER BY start_t',(start,)):
    block=unpack_market(payload)
    if len(block)!=n or block[0][0]!=first or block[-1][0]!=end:raise ValueError('synthetic segment mismatch')
    for row in block:
     if start<row[0]<=cursor:yield row
   for row in self.db.execute('SELECT * FROM open_ticks WHERE t>? AND t<=? ORDER BY t',(start,cursor)):yield tuple(row)
  for t,exchange,receive,book,bid,bid_size,ask,ask_size in rows():
   if last is not None and t<=last:raise ValueError('synthetic replay clock')
   if last is not None and t>last+100:
    n=(t-last)//100-1
    if gaps.pop(t,None)!=(last+100,n):raise ValueError('synthetic gap record mismatch')
    state['missed']+=n
   missing=bid is None or ask is None
   if missing:state['missed']+=1
   mid=None if missing else str((Decimal(bid)+Decimal(ask))/2);action=decisions.get(t);pred={}
   if action is not None:
    if action.get('error_type'):state['faulted']=True
    else:
     pred=action['predictions'];state['decisions']+=1
     if action['on_time']:
      for cid in action['enrolled']:
       if cid not in pending:raise ValueError('synthetic enrollment mismatch')
       roster=pending.pop(cid);cohorts[cid]={'roster':roster,'t0':t,'accounts':{k:Account(10000.) for k in roster}}
   ordinal={}
   for cid,c in cohorts.items():
    for policy,account in c['accounts'].items():
     if account.halted:continue
     call=pred[policy]['call'] if action is not None and action.get('on_time') else None
     for event in account.step(t,mid,call):
      key=account_id(cid,policy);n=ordinal.get(key,0);ordinal[key]=n+1;actual[(t,key,n)]={'cohort':cid,'account':key,'policy':policy,**event}
   last=t
  if last!=cursor or gaps or actual.keys()!=stored.keys() or any(encode(actual[k])!=encode(stored[k]) for k in actual):raise ValueError('synthetic account replay mismatch')
  state.update(timestamp_ms=last,pending=pending,cohorts={cid:{'roster':c['roster'],'t0':c['t0'],'accounts':{k:a.to_dict() for k,a in c['accounts'].items()}} for cid,c in cohorts.items()});return state
 def close(self):
  try:self.db.close()
  finally:self.lock.close()
