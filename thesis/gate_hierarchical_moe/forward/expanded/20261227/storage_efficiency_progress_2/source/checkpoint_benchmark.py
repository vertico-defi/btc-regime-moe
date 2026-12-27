"""Synthetic checkpoint cadence and crash-replay benchmark; no live writer."""
import hashlib,json,os,select,shutil,sqlite3,subprocess,sys,time,uuid,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from account import Account
from storage_monitor import protected_reserve
PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python';N=1235

def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def snapshot(accounts,t):return {'timestamp_ms':t,'accounts':[a.to_dict() for a in accounts]}
def price(i):return f'{100+(i%220)*0.004:.4f}'
def signal(i,k):return (1 if k%17==0 else -1 if k%19==0 else 0) if i%600==0 else None

def child(folder,n,mode):
 folder=Path(folder).absolute();base=ROOT/'tmp/synthetic'
 if base not in folder.parents or folder.resolve()!=folder or mode not in ('full_500ms','incremental_60s') or n not in (33,657):raise ValueError('unsafe synthetic checkpoint fixture')
 folder.mkdir(mode=0o700,parents=True,exist_ok=False);path=folder/'journal.sqlite3';db=sqlite3.connect(path);db.executescript('''PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL;
 CREATE TABLE ticks(t INTEGER PRIMARY KEY,mid TEXT NOT NULL);
 CREATE TABLE signals(t INTEGER NOT NULL,account INTEGER NOT NULL,signal INTEGER NOT NULL,PRIMARY KEY(t,account));
 CREATE TABLE events(t INTEGER NOT NULL,account INTEGER NOT NULL,ordinal INTEGER NOT NULL,payload BLOB NOT NULL,PRIMARY KEY(t,account,ordinal));
 CREATE TABLE decisions(t INTEGER PRIMARY KEY,payload BLOB NOT NULL);
 CREATE TABLE meta(k TEXT PRIMARY KEY,v BLOB NOT NULL);''');accounts=[Account() for _ in range(n)];checkpoint_count=0;checkpoint_bytes=0;peak_wal=0;decision_hash=hashlib.sha256();begin=time.monotonic()
 def checkpoint(t):
  nonlocal checkpoint_count,checkpoint_bytes
  blob=zlib.compress(enc(snapshot(accounts,t)),6);db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',('checkpoint',blob));checkpoint_count+=1;checkpoint_bytes+=len(blob)
 def commit(t):
  nonlocal peak_wal
  db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',('cursor',str(t).encode()));db.commit();wal=Path(str(path)+'-wal');peak_wal=max(peak_wal,wal.stat().st_size if wal.exists() else 0)
 checkpoint(-100);commit(-100)
 for i in range(N):
  t=i*100;mid=price(i);db.execute('INSERT INTO ticks VALUES (?,?)',(t,mid))
  if i%600==0:
   payload=enc({'timestamp_ms':t,'features':[i,0.125,-0.0],'expert_probabilities':[.1,.4,.7],'gating_weights':[.2,.3,.5],'calls':[signal(i,k) for k in range(n)]});packed=zlib.compress(payload,6);db.execute('INSERT INTO decisions VALUES (?,?)',(t,packed));decision_hash.update(str(t).encode()+b'\n'+payload+b'\n')
  for k,a in enumerate(accounts):
   s=signal(i,k)
   if s is not None:db.execute('INSERT INTO signals VALUES (?,?,?)',(t,k,s))
   for ordinal,event in enumerate(a.step(t,mid,s)):db.execute('INSERT INTO events VALUES(?,?,?,?)',(t,k,ordinal,zlib.compress(enc(event),6)))
  if (i+1)%5==0:
   if mode=='full_500ms' or (i+1)%600==0:checkpoint(t)
   commit(t)
 expected=snapshot(accounts,(N-1)*100);expected_path=folder/'expected.json';fd=os.open(expected_path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(enc(expected));f.flush();os.fsync(f.fileno())
 db.execute('INSERT INTO ticks VALUES (?,?)',(N*100,price(N)))
 print(json.dumps({'status':'synthetic_child_ready','mode':mode,'accounts':n,'checkpoint_count':checkpoint_count,'checkpoint_payload_bytes_written':checkpoint_bytes,'wal_peak_sampled_bytes':peak_wal,'decision_sha256':decision_hash.hexdigest(),'seconds':time.monotonic()-begin}),flush=True)
 while True:time.sleep(60)

def recover(folder,child_result):
 path=folder/'journal.sqlite3';wal=Path(str(path)+'-wal');crash_wal=wal.stat().st_size if wal.exists() else 0;db=sqlite3.connect(path)
 try:
  if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('post-crash integrity')
  checkpoint=json.loads(zlib.decompress(db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone()[0]));cursor=int(db.execute("SELECT v FROM meta WHERE k='cursor'").fetchone()[0]);maximum,count=db.execute('SELECT max(t),count(*) FROM ticks').fetchone()
  if cursor!=(N-1)*100 or maximum!=cursor or count!=N:raise ValueError('uncommitted tick was not rolled back')
  accounts=[Account.from_dict(x) for x in checkpoint['accounts']];replayed=0
  for t,mid in db.execute('SELECT t,mid FROM ticks WHERE t>? AND t<=? ORDER BY t',(checkpoint['timestamp_ms'],cursor)):
   signals=dict(db.execute('SELECT account,signal FROM signals WHERE t=?',(t,)));recorded={}
   for k,ordinal,payload in db.execute('SELECT account,ordinal,payload FROM events WHERE t=? ORDER BY account,ordinal',(t,)):recorded.setdefault(k,[]).append(json.loads(zlib.decompress(payload)))
   for k,a in enumerate(accounts):
    actual=a.step(t,mid,signals.get(k))
    if actual!=recorded.get(k,[]):raise ValueError('event replay mismatch')
   replayed+=1
  expected=json.loads((folder/'expected.json').read_text())
  if snapshot(accounts,cursor)!=expected:raise ValueError('recovered account state mismatch')
  digest=hashlib.sha256()
  for t,payload in db.execute('SELECT t,payload FROM decisions ORDER BY t'):digest.update(str(t).encode()+b'\n'+zlib.decompress(payload)+b'\n')
  if digest.hexdigest()!=child_result['decision_sha256']:raise ValueError('decision record mismatch')
  return {'replayed_ticks':replayed,'cursor_ms':cursor,'crash_wal_bytes':crash_wal,'recovered_accounts':len(accounts),'decision_sha256':digest.hexdigest(),'database_bytes_before_close':path.stat().st_size}
 finally:db.close()

def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 if len(sys.argv)==5 and sys.argv[1]=='--child':return child(sys.argv[2],int(sys.argv[3]),sys.argv[4])
 if len(sys.argv)!=1:raise ValueError('invalid invocation')
 if shutil.disk_usage(ROOT).free-protected_reserve()<512*1024**2:raise ValueError('insufficient protected benchmark budget')
 base=ROOT/'tmp/synthetic'/('checkpoint_benchmark_'+uuid.uuid4().hex);base.mkdir(mode=0o700);out=[]
 for n in (33,657):
  for mode in ('full_500ms','incremental_60s'):
   folder=base/(str(n)+'_'+mode);env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1');p=subprocess.Popen([str(PY),'-I','-B',str(Path(__file__).resolve()),'--child',str(folder),str(n),mode],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
   try:
    ready,_,_=select.select([p.stdout],[],[],120)
    if not ready:raise RuntimeError('synthetic checkpoint child timed out')
    line=p.stdout.readline()
    if not line:raise RuntimeError('synthetic checkpoint child failed: '+p.stderr.read().decode(errors='replace')[-1000:])
    data=json.loads(line)
    if data.get('status')!='synthetic_child_ready':raise ValueError('invalid synthetic child result')
    p.kill()
    if p.wait(timeout=10)!=-9:raise ValueError('synthetic child did not terminate')
    data['recovery']=recover(folder,data);data['checkpoint_payload_bytes_per_day']=data['checkpoint_payload_bytes_written']/(N/10)*86400;out.append(data);print(json.dumps({'stage':'synthetic_checkpoint_case','mode':mode,'accounts':n,'replayed_ticks':data['recovery']['replayed_ticks'],'wal_peak_sampled_bytes':data['wal_peak_sampled_bytes']}),flush=True)
   finally:
    if p.poll() is None:p.kill();p.wait(timeout=10)
    p.stdout.close();p.stderr.close()
 result={'status':'pass_synthetic_checkpoint_crash_replay_only','scope':'synthetic_only','simulated_seconds_per_case':N/10,'cases':out,'output':str(base),'limitations':['Prototype journal, not the live cohort journal; full market features and all production model payloads were not exercised.','Both cases commit recorded ticks, signals, decisions and events every 500 ms; the optimized case replays committed records after its latest 60-second full checkpoint.','Abrupt process termination is tested, not power-loss durability.','Snapshot write rates extrapolate a short synthetic workload; actual account state and event rates vary.']};p=ROOT/'receipts/SYNTHETIC_CHECKPOINT_BENCHMARK.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':result['status'],'cases':len(out),'output':str(base)}),flush=True)
if __name__=='__main__':main()
