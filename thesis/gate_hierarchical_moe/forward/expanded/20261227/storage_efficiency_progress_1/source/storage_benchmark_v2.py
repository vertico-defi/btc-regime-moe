"""Lossless synthetic storage experiment; never writes production journals."""
import hashlib,json,os,shutil,sqlite3,sys,time,uuid,zlib
from pathlib import Path
from urllib.parse import quote
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from storage_codec import pack_market,unpack_market,pack_event,unpack_event,pack_decision,unpack_decision
from storage_monitor import protected_reserve
from reference_roster import REFERENCE_SOURCE
PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 receipt=ROOT/'receipts/PARTIAL_ADDITIVE_LOAD.json';r=json.loads(receipt.read_text());src=Path(r['fixture']).absolute();base=ROOT/'tmp/synthetic'
 if r.get('status')!='pass_synthetic_additive_cohort_load_only' or r.get('scope')!='synthetic_only' or base not in src.parents or src.resolve()!=src:raise ValueError('unverified synthetic source')
 if shutil.disk_usage(ROOT).free-protected_reserve()<512*1024**2:raise ValueError('insufficient protected benchmark budget')
 source=src/'paper.sqlite3'
 if source.is_symlink() or not source.is_file():raise ValueError('unsafe source')
 output=base/('storage_benchmark_v2_'+uuid.uuid4().hex);output.mkdir(mode=0o700);target=output/'compact.sqlite3';os.umask(0o077);start=time.monotonic();peak_wal=peak_db=0;observations=0
 db=sqlite3.connect('file:'+quote(str(source),safe='/')+'?mode=ro',uri=True);db.execute('BEGIN');out=sqlite3.connect(target)
 def measure():
  nonlocal peak_wal,peak_db,observations
  wal=Path(str(target)+'-wal');peak_wal=max(peak_wal,wal.stat().st_size if wal.exists() else 0);peak_db=max(peak_db,target.stat().st_size if target.exists() else 0);observations+=1
 def commit():out.commit();measure()
 try:
  if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('source integrity')
  sig=json.loads(db.execute("SELECT v FROM meta WHERE k='signature'").fetchone()[0])
  if sig.get('scope')!='synthetic':raise ValueError('source scope is not synthetic')
  state=json.loads(zlib.decompress(db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone()[0]));keys=sorted(state['accounts']);ids={key:i+1 for i,key in enumerate(keys)}
  if len(keys)!=657 or len(ids)!=len(keys):raise ValueError('synthetic roster mismatch')
  models=sorted({json.loads(key)[1] for key in keys});model_ids={key:i+1 for i,key in enumerate(models)};model_names={v:k for k,v in model_ids.items()};alias_count=0
  out.executescript('''PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL;
   CREATE TABLE accounts(id INTEGER PRIMARY KEY,identity TEXT UNIQUE NOT NULL);
   CREATE TABLE models(id INTEGER PRIMARY KEY,identity TEXT UNIQUE NOT NULL);
   CREATE TABLE market_segments(start_t INTEGER PRIMARY KEY,end_t INTEGER NOT NULL,n INTEGER NOT NULL,payload BLOB NOT NULL);
   CREATE TABLE events(t INTEGER NOT NULL,account_id INTEGER NOT NULL,ordinal INTEGER NOT NULL,payload BLOB NOT NULL,PRIMARY KEY(t,account_id,ordinal)) WITHOUT ROWID;
   CREATE TABLE decisions(t INTEGER PRIMARY KEY,payload BLOB NOT NULL);
   CREATE TABLE meta(k TEXT PRIMARY KEY,v BLOB NOT NULL);
   CREATE TABLE sessions(id TEXT PRIMARY KEY,started_ms INTEGER NOT NULL,previous_checkpoint INTEGER,first_slot INTEGER,ended_ms INTEGER,final_checkpoint INTEGER,clean INTEGER);
   CREATE TABLE daily_marks(t INTEGER NOT NULL,account TEXT NOT NULL,equity REAL,cash REAL NOT NULL,turnover INTEGER NOT NULL,trades INTEGER NOT NULL,max_drawdown REAL NOT NULL,quote_valid INTEGER NOT NULL,PRIMARY KEY(t,account));
   CREATE TABLE cohort_plans(id TEXT PRIMARY KEY,digest TEXT NOT NULL,payload BLOB NOT NULL);''')
  out.executemany('INSERT INTO accounts VALUES(?,?)',[(v,k) for k,v in ids.items()]);out.executemany('INSERT INTO models VALUES(?,?)',[(v,k) for k,v in model_ids.items()]);commit()
  original_market=hashlib.sha256();count=0;blocks=0;cursor=db.execute('SELECT t,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size FROM ticks ORDER BY t')
  while True:
   rows=cursor.fetchmany(1000)
   if not rows:break
   rows=[tuple(x) for x in rows];packed=pack_market(rows)
   if unpack_market(packed)!=rows:raise ValueError('market immediate round trip')
   for row in rows:original_market.update(enc(row)+b'\n')
   out.execute('INSERT INTO market_segments VALUES(?,?,?,?)',(rows[0][0],rows[-1][0],len(rows),packed));count+=len(rows);blocks+=1
   if blocks%10==0:commit();print(json.dumps({'stage':'compact_market','rows':count,'blocks':blocks}),flush=True)
  commit()
  if count!=r['counts']['ticks']:raise ValueError('market count')
  n=0;original_events=hashlib.sha256()
  for t,key,ordinal,payload in db.execute('SELECT t,account,ordinal,payload FROM events ORDER BY t,account,ordinal'):
   packed=pack_event(payload,key);raw=zlib.decompress(payload)
   if unpack_event(packed,key)!=raw:raise ValueError('event immediate round trip')
   original_events.update(enc([t,key,ordinal])+b'\n'+raw+b'\n');out.execute('INSERT INTO events VALUES(?,?,?,?)',(t,ids[key],ordinal,packed));n+=1
   if n%5000==0:commit();print(json.dumps({'stage':'compact_events','rows':n}),flush=True)
  commit()
  if n!=r['counts']['events']:raise ValueError('event count')
  for timestamp,payload in db.execute('SELECT t,payload FROM decisions ORDER BY t'):
   packed=pack_decision(payload,model_ids,REFERENCE_SOURCE)
   if unpack_decision(packed,model_names)!=zlib.decompress(payload):raise ValueError('decision immediate round trip')
   encoded=json.loads(zlib.decompress(packed));alias_count+=sum(type(v) is int for _,v in encoded['predictions']);out.execute('INSERT INTO decisions VALUES(?,?)',(timestamp,packed))
  commit()
  for name in ('meta','sessions','daily_marks','cohort_plans'):
   cols=len(db.execute('PRAGMA table_info('+name+')').fetchall());q='INSERT INTO '+name+' VALUES('+','.join('?'*cols)+')'
   for row in db.execute('SELECT * FROM '+name):out.execute(q,tuple(row))
  commit()
  if out.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('compact integrity')
  recovered_market=hashlib.sha256();recovered_count=0
  for first,last,nrows,payload in out.execute('SELECT start_t,end_t,n,payload FROM market_segments ORDER BY start_t'):
   rows=unpack_market(payload)
   if len(rows)!=nrows or rows[0][0]!=first or rows[-1][0]!=last:raise ValueError('market segment boundaries')
   for row in rows:recovered_market.update(enc(row)+b'\n');recovered_count+=1
  if recovered_count!=count or recovered_market.digest()!=original_market.digest():raise ValueError('independent market reconstruction')
  recovered_events=hashlib.sha256();n2=0
  for t,key,ordinal,payload in out.execute('SELECT e.t,a.identity,e.ordinal,e.payload FROM events e JOIN accounts a ON a.id=e.account_id ORDER BY e.t,a.identity,e.ordinal'):
   raw=unpack_event(payload,key);recovered_events.update(enc([t,key,ordinal])+b'\n'+raw+b'\n');n2+=1
  if n2!=n or recovered_events.digest()!=original_events.digest():raise ValueError('independent event reconstruction')
  for (ta,original),(tb,packed) in zip(db.execute('SELECT t,payload FROM decisions ORDER BY t'),out.execute('SELECT t,payload FROM decisions ORDER BY t')):
   if ta!=tb or zlib.decompress(original)!=unpack_decision(packed,model_names):raise ValueError('independent decision reconstruction')
  if db.execute('SELECT count(*) FROM decisions').fetchone()[0]!=out.execute('SELECT count(*) FROM decisions').fetchone()[0]:raise ValueError('decision count mismatch')
  for name in ('meta','sessions','daily_marks','cohort_plans'):
   a=db.execute('SELECT * FROM '+name+' ORDER BY 1').fetchall();b=out.execute('SELECT * FROM '+name+' ORDER BY 1').fetchall()
   if a!=b:raise ValueError('verbatim table mismatch '+name)
  original_tables={name:int(size) for name,size in db.execute('SELECT name,sum(pgsize) FROM dbstat GROUP BY name')};compact_tables={name:int(size) for name,size in out.execute('SELECT name,sum(pgsize) FROM dbstat GROUP BY name')};tick_min,tick_max=db.execute('SELECT min(t),max(t) FROM ticks').fetchone();sim_seconds=(tick_max-tick_min+100)/1000;account_seconds=sum(len(c['roster'])*(tick_max-c['t0']+100)/1000 for c in state['cohort_index'].values());avg_accounts=account_seconds/sim_seconds
  checkpoint=db.execute("SELECT length(v) FROM meta WHERE k='checkpoint'").fetchone()[0];wal_before_close=Path(str(target)+'-wal').stat().st_size if Path(str(target)+'-wal').exists() else 0
 finally:out.close();db.close()
 actual_target=target.stat().st_size;source_size=source.stat().st_size;days=sim_seconds/86400
 result={'status':'pass_synthetic_lossless_storage_benchmark_v2_only','scope':'synthetic_only','source_receipt_sha256':sha(receipt),'codec_sha256':sha(HERE/'storage_codec.py'),'synthetic_seconds':sim_seconds,'average_active_accounts':avg_accounts,'max_active_accounts':657,'market_rows':count,'event_rows':n,'decisions':r['decision_count'],'exact_prediction_alias_occurrences':alias_count,'source_database_bytes':source_size,'compact_database_bytes':actual_target,'source_table_bytes':original_tables,'compact_table_bytes':compact_tables,'source_final_checkpoint_blob_bytes':checkpoint,'source_dashboard_test_log_bytes':(src/'synthetic_dashboard.log').stat().st_size,'compact_wal_peak_sampled_bytes':peak_wal,'compact_db_peak_sampled_bytes':peak_db,'compact_wal_bytes_before_close':wal_before_close,'wal_sample_count':observations,'source_market_sha256':original_market.hexdigest(),'reconstructed_market_sha256':recovered_market.hexdigest(),'source_event_sha256':original_events.hexdigest(),'reconstructed_event_sha256':recovered_events.hexdigest(),'seconds':round(time.monotonic()-start,3),'output':str(output),'limitations':['Synthetic data compressibility, event frequency and cohort duty cycle may differ from live operation.','Market, event and decision reconstruction was verified; production journal, storage migration and crash recovery are not implemented or certified by this benchmark.','Original WAL peak was not recorded. Compact WAL peak is sampled at commits, not a continuous upper bound.','The synthetic dashboard log is a test artifact; no live operational-log growth has been measured.','Full-cohort projections must adjust for the partial-cohort duty cycle and missing daily marks.']}
 outpath=ROOT/'receipts/SYNTHETIC_STORAGE_BENCHMARK_V2.json';fd=os.open(outpath,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in result.items() if k not in ('source_table_bytes','compact_table_bytes','limitations')},sort_keys=True),flush=True)
if __name__=='__main__':main()
