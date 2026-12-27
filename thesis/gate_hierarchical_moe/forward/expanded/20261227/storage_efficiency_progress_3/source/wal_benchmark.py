"""Synthetic SQLite WAL checkpoint-frequency comparison; no live changes."""
import json,os,select,shutil,sqlite3,subprocess,sys,time,uuid
from pathlib import Path
from urllib.parse import quote
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));from storage_monitor import protected_reserve
PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'
def io_write():
 for line in Path('/proc/self/io').read_text().splitlines():
  if line.startswith('write_bytes:'):return int(line.split()[1])
 raise ValueError('write accounting unavailable')
def source_rows():
 r=json.loads((ROOT/'receipts/SYNTHETIC_33_STORAGE_PROJECTION.json').read_text());folder=Path(r['output']).absolute();base=ROOT/'tmp/synthetic';path=folder/'baseline.sqlite3'
 if r.get('scope')!='synthetic_only_not_live_pilot' or base not in folder.parents or folder.resolve()!=folder or path.is_symlink():raise ValueError('unsafe synthetic source')
 db=sqlite3.connect('file:'+quote(str(path),safe='/')+'?mode=ro',uri=True)
 try:
  ticks=db.execute('SELECT * FROM ticks ORDER BY t LIMIT 5000').fetchall()
  if len(ticks)!=5000:raise ValueError('insufficient synthetic ticks')
  lo,hi=ticks[0][0],ticks[-1][0];events=db.execute('SELECT * FROM events WHERE t>=? AND t<=? ORDER BY t,account,ordinal',(lo,hi)).fetchall();decisions=db.execute('SELECT * FROM decisions WHERE t>=? AND t<=? ORDER BY t',(lo,hi)).fetchall();checkpoint=db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone()[0]
  return ticks,events,decisions,checkpoint
 finally:db.close()
def child(folder,threshold):
 folder=Path(folder).absolute();base=ROOT/'tmp/synthetic'
 if base not in folder.parents or folder.resolve()!=folder or threshold not in (256,1000,4000):raise ValueError('unsafe synthetic WAL fixture')
 ticks,events,decisions,checkpoint=source_rows();ev={};de={}
 for row in events:ev.setdefault(row[0],[]).append(row)
 for row in decisions:de[row[0]]=row
 folder.mkdir(mode=0o700,parents=True,exist_ok=False);path=folder/'wal.sqlite3';before=io_write();db=sqlite3.connect(path);db.executescript('''PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL;
 CREATE TABLE ticks(t INTEGER PRIMARY KEY,exchange_ms INTEGER,receive_ms INTEGER,book_id TEXT,bid TEXT,bid_size TEXT,ask TEXT,ask_size TEXT);
 CREATE TABLE events(t INTEGER NOT NULL,account TEXT NOT NULL,ordinal INTEGER NOT NULL,payload BLOB NOT NULL,PRIMARY KEY(t,account,ordinal));
 CREATE TABLE decisions(t INTEGER PRIMARY KEY,payload BLOB NOT NULL); CREATE TABLE meta(k TEXT PRIMARY KEY,v BLOB NOT NULL);''');db.execute('PRAGMA wal_autocheckpoint='+str(threshold));peak=0;latencies=[];start=time.monotonic()
 for i in range(0,len(ticks),5):
  batch=ticks[i:i+5];db.executemany('INSERT INTO ticks VALUES(?,?,?,?,?,?,?,?)',batch)
  for row in batch:
   for e in ev.get(row[0],[]):db.execute('INSERT INTO events VALUES(?,?,?,?)',e)
   if row[0] in de:db.execute('INSERT INTO decisions VALUES(?,?)',de[row[0]])
  db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',('checkpoint',checkpoint));began=time.perf_counter_ns();db.commit();latencies.append((time.perf_counter_ns()-began)/1e6);wal=Path(str(path)+'-wal');peak=max(peak,wal.stat().st_size if wal.exists() else 0)
 after=io_write();db.execute('INSERT INTO ticks VALUES(?,?,?,?,?,?,?,?)',(ticks[-1][0]+100,None,None,None,None,None,None,None));latencies.sort();pos=(len(latencies)-1)*.99;lo=int(pos);p99=latencies[lo]+(latencies[min(lo+1,len(latencies)-1)]-latencies[lo])*(pos-lo)
 print(json.dumps({'status':'synthetic_wal_child_ready','threshold_pages':threshold,'commits':len(latencies),'wal_peak_sampled_bytes':peak,'process_write_bytes':max(0,after-before),'commit_p99_ms':p99,'commit_max_ms':max(latencies),'seconds':time.monotonic()-start}),flush=True)
 while True:time.sleep(60)
def recover(folder):
 ticks,events,decisions,checkpoint=source_rows();path=folder/'wal.sqlite3';wal=Path(str(path)+'-wal');crash_wal=wal.stat().st_size if wal.exists() else 0;db=sqlite3.connect(path)
 try:
  if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or db.execute('SELECT * FROM ticks ORDER BY t').fetchall()!=ticks or db.execute('SELECT * FROM events ORDER BY t,account,ordinal').fetchall()!=events or db.execute('SELECT * FROM decisions ORDER BY t').fetchall()!=decisions or db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone()[0]!=checkpoint:raise ValueError('synthetic WAL crash reconstruction mismatch')
  return {'recovered_ticks':len(ticks),'recovered_events':len(events),'recovered_decisions':len(decisions),'crash_wal_bytes':crash_wal}
 finally:db.close()
def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 if len(sys.argv)==4 and sys.argv[1]=='--child':return child(sys.argv[2],int(sys.argv[3]))
 if len(sys.argv)!=1 or shutil.disk_usage(ROOT).free-protected_reserve()<512*1024**2:raise ValueError('invalid invocation or insufficient protected budget')
 base=ROOT/'tmp/synthetic'/('wal_benchmark_'+uuid.uuid4().hex);base.mkdir(mode=0o700);cases=[]
 for threshold in (256,1000,4000):
  folder=base/str(threshold);env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1');p=subprocess.Popen([str(PY),'-I','-B',str(Path(__file__).resolve()),'--child',str(folder),str(threshold)],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  try:
   ready,_,_=select.select([p.stdout],[],[],120)
   if not ready:raise RuntimeError('synthetic WAL child timed out')
   line=p.stdout.readline()
   if not line:raise RuntimeError('synthetic WAL child failed: '+p.stderr.read().decode(errors='replace')[-1000:])
   result=json.loads(line)
   if result.get('status')!='synthetic_wal_child_ready':raise ValueError('invalid WAL child result')
   p.kill()
   if p.wait(timeout=10)!=-9:raise ValueError('synthetic child did not terminate')
   result['recovery']=recover(folder);result['final_database_bytes']=(folder/'wal.sqlite3').stat().st_size;cases.append(result);print(json.dumps({'stage':'synthetic_wal_case','threshold_pages':threshold,'commits':result['commits'],'wal_peak_sampled_bytes':result['wal_peak_sampled_bytes']}),flush=True)
  finally:
   if p.poll() is None:p.kill();p.wait(timeout=10)
   p.stdout.close();p.stderr.close()
 result={'status':'pass_synthetic_wal_crash_comparison_only','scope':'synthetic_only','cases':cases,'output':str(base),'limitations':['Synthetic 33-policy subset, not the live writer; SQLite page and event patterns can differ in production.','WAL sizes are sampled after commits; short transient peaks may be missed.','Process-kill recovery does not prove power-loss durability.','No live SQLite settings or checkpoint policies are changed.']};out=ROOT/'receipts/SYNTHETIC_WAL_COMPARISON.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':result['status'],'cases':len(cases)}),flush=True)
if __name__=='__main__':main()
