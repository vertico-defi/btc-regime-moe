"""Synthetic 33-policy storage projection; never an operational pilot."""
import hashlib,json,os,shutil,sqlite3,sys,time,uuid,zlib
from pathlib import Path
from urllib.parse import quote
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from storage_codec import pack_market,unpack_market,pack_event,unpack_event,pack_decision,unpack_decision
from storage_monitor import protected_reserve
from reference_roster import REFERENCE_SOURCE
PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'
def encode(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 r=json.loads((ROOT/'receipts/PARTIAL_ADDITIVE_LOAD.json').read_text());source=Path(r['fixture']).absolute();base=ROOT/'tmp/synthetic'
 if r.get('scope')!='synthetic_only' or r.get('status')!='pass_synthetic_additive_cohort_load_only' or base not in source.parents or source.resolve()!=source:raise ValueError('unsafe synthetic source')
 if shutil.disk_usage(ROOT).free-protected_reserve()<512*1024**2:raise ValueError('insufficient protected benchmark budget')
 p=source/'paper.sqlite3';db=sqlite3.connect('file:'+quote(str(p),safe='/')+'?mode=ro',uri=True);db.execute('BEGIN');state=json.loads(zlib.decompress(db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone()[0]));cohort='second';roster=list(REFERENCE_SOURCE)+[f'6A.{k}.p20.e{s}' for s in (42,43,44) for k in ('G','GC','H','S','P')];index=state['cohort_index'][cohort]
 if len(set(roster))!=33 or not set(roster)<=set(index['roster']):raise ValueError('synthetic subset roster')
 start=index['t0'];end=state['timestamp_ms'];seconds=(end-start+100)/1000;account_keys=[json.dumps([cohort,k],ensure_ascii=True,separators=(',',':')) for k in roster];account_ids={k:i+1 for i,k in enumerate(sorted(account_keys))};model_ids={k:i+1 for i,k in enumerate(sorted(roster))};names={v:k for k,v in model_ids.items()};output=base/('storage_projection_33_'+uuid.uuid4().hex);output.mkdir(mode=0o700);paths=[output/'baseline.sqlite3',output/'compact.sqlite3'];b=sqlite3.connect(paths[0]);c=sqlite3.connect(paths[1]);peaks=[0,0];dbpeaks=[0,0];ticks=events=decisions=0
 def commit():
  for i,conn in enumerate((b,c)):
   conn.commit();wal=Path(str(paths[i])+'-wal');peaks[i]=max(peaks[i],wal.stat().st_size if wal.exists() else 0);dbpeaks[i]=max(dbpeaks[i],paths[i].stat().st_size if paths[i].exists() else 0)
 try:
  for conn in (b,c):conn.executescript('PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL; CREATE TABLE decisions(t INTEGER PRIMARY KEY,payload BLOB NOT NULL); CREATE TABLE meta(k TEXT PRIMARY KEY,v BLOB NOT NULL); CREATE TABLE daily_marks(t INTEGER NOT NULL,account TEXT NOT NULL,equity REAL,cash REAL,turnover INTEGER,trades INTEGER,max_drawdown REAL,quote_valid INTEGER,PRIMARY KEY(t,account));')
  b.executescript('CREATE TABLE ticks(t INTEGER PRIMARY KEY,exchange_ms INTEGER,receive_ms INTEGER,book_id TEXT,bid TEXT,bid_size TEXT,ask TEXT,ask_size TEXT);CREATE TABLE events(t INTEGER NOT NULL,account TEXT NOT NULL,ordinal INTEGER NOT NULL,payload BLOB NOT NULL,PRIMARY KEY(t,account,ordinal));')
  c.executescript('CREATE TABLE market_segments(start_t INTEGER PRIMARY KEY,end_t INTEGER,n INTEGER,payload BLOB);CREATE TABLE accounts(id INTEGER PRIMARY KEY,identity TEXT UNIQUE NOT NULL);CREATE TABLE models(id INTEGER PRIMARY KEY,identity TEXT UNIQUE NOT NULL);CREATE TABLE events(t INTEGER NOT NULL,account_id INTEGER NOT NULL,ordinal INTEGER NOT NULL,payload BLOB NOT NULL,PRIMARY KEY(t,account_id,ordinal)) WITHOUT ROWID;')
  c.executemany('INSERT INTO accounts VALUES(?,?)',[(v,k) for k,v in account_ids.items()]);c.executemany('INSERT INTO models VALUES(?,?)',[(v,k) for k,v in model_ids.items()]);checkpoint={'kind':'synthetic_storage_projection_only','timestamp_ms':end,'accounts':{k:state['accounts'][k] for k in account_keys},'cohort':cohort,'t0':start};blob=zlib.compress(encode(checkpoint),6)
  for conn in (b,c):conn.execute('INSERT INTO meta VALUES(?,?)',('checkpoint',blob))
  commit();cursor=db.execute('SELECT t,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size FROM ticks WHERE t>=? ORDER BY t',(start,));market_hash=hashlib.sha256()
  while True:
   rows=[tuple(x) for x in cursor.fetchmany(1000)]
   if not rows:break
   packed=pack_market(rows)
   if unpack_market(packed)!=rows:raise ValueError('market round trip')
   b.executemany('INSERT INTO ticks VALUES(?,?,?,?,?,?,?,?)',rows);c.execute('INSERT INTO market_segments VALUES(?,?,?,?)',(rows[0][0],rows[-1][0],len(rows),packed));ticks+=len(rows)
   for row in rows:market_hash.update(encode(row)+b'\n')
   if ticks%10000==0:commit();print(json.dumps({'stage':'synthetic_33_market','rows':ticks}),flush=True)
  commit();event_hash=hashlib.sha256()
  for t,key,ordinal,payload in db.execute('SELECT t,account,ordinal,payload FROM events WHERE t>=? ORDER BY t,account,ordinal',(start,)):
   if key not in account_ids:continue
   packed=pack_event(payload,key);raw=zlib.decompress(payload)
   if unpack_event(packed,key)!=raw:raise ValueError('event round trip')
   event_hash.update(encode([t,key,ordinal])+b'\n'+raw+b'\n');b.execute('INSERT INTO events VALUES(?,?,?,?)',(t,key,ordinal,payload));c.execute('INSERT INTO events VALUES(?,?,?,?)',(t,account_ids[key],ordinal,packed));events+=1
   if events%2000==0:commit()
  commit()
  for t,payload in db.execute('SELECT t,payload FROM decisions WHERE t>=? ORDER BY t',(start,)):
   action=json.loads(zlib.decompress(payload));pred=action['predictions'];intents=action['prepared_entry_intents'].get(cohort)
   if not set(roster)<=set(pred) or intents is None or not set(roster)<=set(intents):raise ValueError('subset decision coverage')
   action['predictions']={k:pred[k] for k in roster};action['prepared_entry_intents']={cohort:{k:intents[k] for k in roster}};action['enrolled']=[x for x in action['enrolled'] if x==cohort];raw=encode(action);original=zlib.compress(raw,6);packed=pack_decision(original,model_ids,REFERENCE_SOURCE)
   if unpack_decision(packed,names)!=raw:raise ValueError('decision round trip')
   b.execute('INSERT INTO decisions VALUES(?,?)',(t,original));c.execute('INSERT INTO decisions VALUES(?,?)',(t,packed));decisions+=1
  commit()
  if decisions<96 or ticks<1 or b.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or c.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('synthetic projection integrity')
  mh=hashlib.sha256();n=0
  for (payload,) in c.execute('SELECT payload FROM market_segments ORDER BY start_t'):
   for row in unpack_market(payload):mh.update(encode(row)+b'\n');n+=1
  if n!=ticks or mh.digest()!=market_hash.digest():raise ValueError('market reconstruction')
  eh=hashlib.sha256();n=0
  for t,key,ordinal,payload in c.execute('SELECT e.t,a.identity,e.ordinal,e.payload FROM events e JOIN accounts a ON a.id=e.account_id ORDER BY e.t,a.identity,e.ordinal'):
   eh.update(encode([t,key,ordinal])+b'\n'+unpack_event(payload,key)+b'\n');n+=1
  if n!=events or eh.digest()!=event_hash.digest():raise ValueError('event reconstruction')
  for (t,payload),(u,packed) in zip(b.execute('SELECT t,payload FROM decisions ORDER BY t'),c.execute('SELECT t,payload FROM decisions ORDER BY t')):
   if t!=u or zlib.decompress(payload)!=unpack_decision(packed,names):raise ValueError('decision reconstruction')
  table_bytes=[{name:int(size) for name,size in conn.execute('SELECT name,sum(pgsize) FROM dbstat GROUP BY name')} for conn in (b,c)]
 finally:c.close();b.close();db.close()
 sizes=[p.stat().st_size for p in paths];days=seconds/86400;perday=[v/days for v in sizes];projections={str(n):[int(rate*n) for rate in perday] for n in (1,7,30,90)}
 result={'status':'pass_synthetic_33_policy_storage_projection_only','scope':'synthetic_only_not_live_pilot','source_receipt_sha256':sha(ROOT/'receipts/PARTIAL_ADDITIVE_LOAD.json'),'codec_sha256':sha(HERE/'storage_codec.py'),'synthetic_seconds':seconds,'accounts':33,'ticks':ticks,'events':events,'decisions':decisions,'baseline_database_bytes':sizes[0],'compact_database_bytes':sizes[1],'baseline_table_bytes':table_bytes[0],'compact_table_bytes':table_bytes[1],'baseline_wal_peak_sampled_bytes':peaks[0],'compact_wal_peak_sampled_bytes':peaks[1],'baseline_db_peak_sampled_bytes':dbpeaks[0],'compact_db_peak_sampled_bytes':dbpeaks[1],'checkpoint_blob_bytes':len(blob),'projected_bytes_per_day_baseline':perday[0],'projected_bytes_per_day_compact':perday[1],'projected_database_bytes_by_day_baseline_compact':projections,'market_sha256':market_hash.hexdigest(),'event_sha256':event_hash.hexdigest(),'output':str(output),'limitations':['Synthetic-only subset projection, not the actual 33-account live pilot; source market behavior, event rates and compressibility can differ.','Daily marks were absent in the short source interval; their future storage and all operational log growth are excluded.','WAL peaks were sampled after batched commits; production checkpoint cadence and peak temporary storage remain unmeasured.','Existing production journal is unchanged; prototype block storage has not passed connected crash-recovery or real-time acceptance.','Unrelated filesystem growth and changing free space are not included.']};out=ROOT/'receipts/SYNTHETIC_33_STORAGE_PROJECTION.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in result.items() if k not in ('baseline_table_bytes','compact_table_bytes','limitations')},sort_keys=True),flush=True)
if __name__=='__main__':main()
