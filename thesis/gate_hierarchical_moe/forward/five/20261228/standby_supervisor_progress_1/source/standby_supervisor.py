"""Persistent data-only standby supervisor; cannot retire or enroll accounts."""
import fcntl,json,os,signal,subprocess,sys,time,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));sys.path.append(str(EX/'gate_moe_forward_expanded/src'))
import guard4b as g
import standby_readiness as readiness
from clock_guard import ClockProbe
from five_pilot_plan import evaluate
from standby_entry import PY,SOURCES,ROSTER,sha,check_plan
BASE=ROOT/'production';STATE=BASE/'standby_supervisor.json'
def write(state):
 tmp=BASE/('standby_supervisor.'+str(os.getpid())+'.tmp');fd=os.open(tmp,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(state,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(tmp,STATE)
def make_plan(folder):
 if readiness.inspect()['status']!='standby_prerequisites_pass_only':raise ValueError('standby prerequisites not satisfied')
 current=evaluate();state=json.loads((ROOT/'pilot/supervisor.json').read_text());pilot=Path(state['folder']).absolute()
 if pilot.parent!=ROOT/'pilot' or pilot.resolve()!=pilot or pilot.is_symlink():raise ValueError('unsafe pilot folder')
 receipt=pilot/'PILOT_RECOVERY_INDEPENDENT.json';budget=current['drain_bytes']+current['synthetic_own_operating_allowance_bytes']+current['unexplained_24h_allowance_bytes']+current['legacy_24h_allowance_bytes']
 plan={'status':'data_only_standby_plan','roster':list(ROSTER),'source_sha256':{n:sha(HERE/n) for n in SOURCES},'pilot_folder':str(pilot),'pilot_receipt_sha256':sha(receipt),'drain_bytes':budget}
 if folder.parent!=BASE or folder.resolve()!=folder or folder.is_symlink():raise ValueError('unsafe standby plan folder')
 folder.mkdir(mode=0o700,exist_ok=True)
 if (folder/'paper.sqlite3').exists() or (folder/'standby_plan.json').exists():raise ValueError('refusing to overwrite existing standby work')
 path=folder/'standby_plan.json';tmp=folder/('standby_plan.'+uuid.uuid4().hex+'.tmp');fd=os.open(tmp,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(plan,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 os.link(tmp,path,follow_symlinks=False)
 check_plan(folder);return plan
def main():
 if Path(sys.executable).resolve()!=PY.resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
 os.umask(0o077);BASE.mkdir(mode=0o700,parents=True,exist_ok=True)
 if BASE.is_symlink() or BASE.resolve()!=BASE or BASE.stat().st_uid!=os.getuid() or BASE.stat().st_mode&0o077:raise ValueError('unsafe standby supervisor directory')
 fd=os.open(BASE/'standby_supervisor.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'a+') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);state=json.loads(STATE.read_text()) if STATE.exists() else {'scope':'data_only_standby','attempts':0};state['supervisor_pid']=os.getpid()
  child=state.get('worker_pid');ident=g.identity(child) if child else None
  if ident and ident['ticks']==state.get('worker_start_ticks') and ident['state'] not in ('Z','X'):raise RuntimeError('existing standby worker is alive; do not duplicate')
  state.update(worker_pid=None,worker_start_ticks=None);stop=[]
  for signum in (signal.SIGTERM,signal.SIGINT):signal.signal(signum,lambda s,f:stop.append(s))
  probe=ClockProbe(ROOT,EX)
  while not stop:
   ready=readiness.inspect();sample=probe.read()
   if ready['status']!='standby_prerequisites_pass_only' or sample['alerts'] or sample['warnings']:
    state.update(status='waiting_for_verified_standby_prerequisites',checks=ready['checks'],guard_alerts=sample['alerts']);write(state);time.sleep(30);continue
   for _ in range(3):
    sample=probe.read()
    if sample['alerts'] or sample['warnings']:break
    time.sleep(2)
   else:break
  if stop:return
  if state.get('folder'):
   folder=Path(state['folder']).absolute()
   if folder.parent!=BASE or folder.resolve()!=folder or folder.is_symlink():raise ValueError('unsafe saved standby folder')
   if not (folder/'standby_plan.json').exists() and state.get('status')=='sealing_data_only_plan':make_plan(folder)
   check_plan(folder)
  else:
   folder=BASE/('standby_'+uuid.uuid4().hex);state.update(status='sealing_data_only_plan',folder=str(folder));write(state);make_plan(folder);state.update(status='data_only_plan_sealed');write(state)
  while not stop:
   if state.get('attempts',0)>=3:state.update(status='standby_stopped_for_review',reason='bounded retry limit reached');write(state);return
   ready=readiness.inspect();sample=probe.read()
   if ready['status']!='standby_prerequisites_pass_only' or sample['alerts'] or sample['warnings']:
    state.update(status='waiting_for_stable_guard',guard_alerts=sample['alerts']);write(state);time.sleep(30);continue
   check_plan(folder);env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1');p=subprocess.Popen([*g._idle_io(),str(PY),'-I','-B',str(HERE/'standby_entry.py'),'--folder',str(folder)],cwd=ROOT,env=env,stdin=subprocess.DEVNULL,start_new_session=True,preexec_fn=lambda:os.nice(15));ident=g.identity(p.pid)
   if not ident:raise RuntimeError('standby worker identity unavailable')
   state.update(status='data_only_standby_running',worker_pid=p.pid,worker_start_ticks=ident['ticks'],attempts=state.get('attempts',0)+1);write(state)
   next_check=0.;unhealthy=None;sent=False
   while p.poll() is None:
    if time.monotonic()>=next_check:
     next_check=time.monotonic()+10;ready=readiness.inspect();sample=probe.read();bad=ready['status']!='standby_prerequisites_pass_only' or bool(sample['alerts'] or sample['warnings']);unhealthy=(unhealthy or time.monotonic()) if bad else None
    if not sent and (stop or (unhealthy is not None and time.monotonic()-unhealthy>=10)):
     current=g.identity(p.pid)
     if not current or current['ticks']!=ident['ticks'] or current['parent']!=os.getpid():raise RuntimeError('standby child identity changed')
     p.terminate();sent=True;state.update(status='data_only_standby_draining');write(state)
    time.sleep(2)
   code=p.wait();state.update(worker_pid=None,worker_start_ticks=None,returncode=code,status='standby_stopped' if stop else 'standby_restart_pending');write(state)
   if not stop:time.sleep(30)
if __name__=='__main__':main()
