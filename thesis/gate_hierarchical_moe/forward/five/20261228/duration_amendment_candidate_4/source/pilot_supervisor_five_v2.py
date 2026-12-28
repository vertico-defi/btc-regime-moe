"""Wait for verified capacity, then run isolated pilot sessions; never deploy."""
import fcntl,json,os,signal,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));sys.path.append(str(EX/'gate_moe_forward_expanded/src'))
import guard4b as g
from clock_guard import ClockProbe
from five_pilot_plan import evaluate
PY=EX/'macrohft_benchmark/.venv311/bin/python';STATE=ROOT/'pilot/supervisor.json';LOCKED=False
def write(s):
 tmp=STATE.with_name('supervisor.'+str(os.getpid())+'.tmp');fd=os.open(tmp,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(s,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(tmp,STATE)
def command(*args):
 p=subprocess.run([str(PY),'-I','-B',*map(str,args)],cwd=ROOT,stdin=subprocess.DEVNULL,timeout=240)
 if p.returncode:raise RuntimeError('verification command failed: '+str(args[0]))
def latest_session(folder):
 import sqlite3
 db=sqlite3.connect((folder/'paper.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=5)
 try:
  row=db.execute('SELECT id,clean FROM sessions ORDER BY started_ms DESC LIMIT 1').fetchone()
  if not row or row[1]!=1:raise ValueError('pilot session was not cleanly closed')
  return row[0]
 finally:db.close()
def three_on_time(folder):
 import sqlite3,zlib
 try:
  db=sqlite3.connect((folder/'paper.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)
  try:rows=db.execute('SELECT t,payload FROM decisions ORDER BY t DESC LIMIT 12').fetchall()
  finally:db.close()
  streak=0;last=None
  for t,payload in reversed(rows):
   a=json.loads(zlib.decompress(payload));valid=a.get('on_time') is True and a.get('risk_allowed') is True and set(a.get('predictions',{}))=={'VOL','NET','FIX','GATE','REG'}
   streak=(streak+1 if last is not None and t-last==60000 else 1) if valid else 0;last=t
   if streak>=3:return True
 except (OSError,ValueError,TypeError,KeyError,sqlite3.Error):pass
 return False
def main():
 global LOCKED
 if Path(sys.executable).resolve()!=PY.resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
 os.umask(0o077);STATE.parent.mkdir(mode=0o700,parents=True,exist_ok=True);fd=os.open(STATE.parent/'supervisor.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'a+') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);LOCKED=True;state=json.loads(STATE.read_text()) if STATE.exists() else {'scope':'isololated_five_pilot_only','completed_sessions':[]};state['supervisor_pid']=os.getpid()
  child=state.get('worker_pid');ident=g.identity(child) if child else None
  if ident and ident['ticks']==state.get('worker_start_ticks') and ident['state'] not in ('Z','X'):raise RuntimeError('existing pilot worker is alive; preserve it and do not duplicate')
  stop=[]
  for signum in (signal.SIGTERM,signal.SIGINT):signal.signal(signum,lambda s,f:stop.append(s))
  probe=ClockProbe(ROOT,EX)
  while not stop:
   if (ROOT/'storage_baseline_receipt.json').is_file() and not (ROOT/'storage_baseline_audit.json').exists():
    state.update(status='auditing_completed_storage_baseline',worker_pid=None);write(state);command(HERE/'audit_storage_baseline.py')
   report=evaluate();sample=probe.read();healthy=not sample['alerts'] and not sample['warnings']
   if report['status']=='pilot_preflight_pass_pending_independent_review' and healthy:break
   state.update(status='waiting_for_verified_pilot_prerequisites',reasons=report['reasons'],checks=report['checks'],free_bytes=report['free_bytes'],required_free_bytes=report['required_free_bytes'],guard_alerts=sample['alerts']);write(state);time.sleep(30)
  if stop:return
  for _ in range(3):
   sample=probe.read()
   if sample['alerts'] or sample['warnings']:raise RuntimeError('live-service guard became unhealthy')
   time.sleep(2)
  drafts=[p for p in (ROOT/'pilot').iterdir() if p.is_dir() and (p/'draft.json').is_file()]
  if len(drafts)>1:raise RuntimeError('multiple pilot drafts require manual reconciliation')
  if not drafts:command(HERE/'seal_pilot_plan.py');drafts=[p for p in (ROOT/'pilot').iterdir() if p.is_dir() and (p/'draft.json').is_file()]
  if len(drafts)!=1:raise RuntimeError('pilot draft missing')
  folder=drafts[0]
  if not (folder/'plan.json').exists():command(HERE/'verify_pilot_plan.py',folder)
  __import__('duration_amendment').verify(folder);state.update(status='isolated_pilot_plan_ready',folder=str(folder));write(state)
  for number in range(len(state['completed_sessions'])+1,3):
   if stop:break
   env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1');p=subprocess.Popen([str(PY),'-I','-B',str(HERE/'pilot_entry_five_v2.py'),'run','--folder',str(folder)],cwd=ROOT,env=env,stdin=subprocess.DEVNULL,start_new_session=True);ident=g.identity(p.pid)
   if not ident:raise RuntimeError('pilot worker identity unavailable')
   state.update(status='isolated_pilot_running',worker_pid=p.pid,worker_start_ticks=ident['ticks'],session_number=number);write(state)
   unhealthy=None;sent=False;next_dashboard=0.
   while p.poll() is None:
    sample=probe.read();bad=bool(sample['alerts'] or sample['warnings']);unhealthy=(unhealthy or time.monotonic()) if bad else None
    if not sent and (stop or (unhealthy is not None and time.monotonic()-unhealthy>=10)):
     current=g.identity(p.pid)
     if not current or current['ticks']!=ident['ticks'] or current['parent']!=os.getpid():raise RuntimeError('pilot worker identity changed')
     os.kill(p.pid,signal.SIGTERM);sent=True;state.update(status='pilot_graceful_drain_requested');write(state)
    if number==1 and not (folder/'DASHBOARD_ISOLATION.json').exists() and time.monotonic()>=next_dashboard and three_on_time(folder):
     next_dashboard=time.monotonic()+30
     try:command(HERE/'audit_pilot_dashboard.py',folder)
     except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as exc:state['dashboard_last_error']=str(exc);write(state)
    time.sleep(2)
   code=p.wait();state.update(worker_pid=None,worker_start_ticks=None,returncode=code);write(state)
   if code or sent:raise RuntimeError('pilot stopped or drained under guard; review before resuming')
   if number==1 and not (folder/'DASHBOARD_ISOLATION.json').is_file():raise RuntimeError('pilot dashboard isolation evidence is missing')
   sid=latest_session(folder);state.update(status='assessing_closed_pilot_session',session_id=sid);write(state);command(HERE/'assess_pilot_five.py',folder,sid);state['completed_sessions'].append(sid);write(state)
  state.update(status='pilot_reconstruction_complete_independent_oracle_and_production_pending',worker_pid=None,worker_start_ticks=None);write(state)
if __name__=='__main__':
 try:main()
 except BaseException as exc:
  try:
   if LOCKED:
    value=json.loads(STATE.read_text()) if STATE.exists() else {};value.update(status='pilot_supervisor_stopped_for_review',error_type=type(exc).__name__,reason=str(exc));write(value)
  except Exception:pass
  raise
