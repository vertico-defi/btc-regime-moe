"""Durable isolated pilot supervisor. It does not launch production."""
import fcntl,json,os,selectors,signal,subprocess,sys,time,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE))
import guard4b
from dashboard_fixture import open_database
from pilot_plan import check
from prep_gate import PrepGate
PY=EX/'macrohft_benchmark/.venv311/bin/python';STATE=ROOT/'pilot/supervisor.json'

def write(value):
 tmp=STATE.with_name(STATE.name+'.tmp');fd=os.open(tmp,os.O_CREAT|os.O_TRUNC|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(value,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(tmp,STATE)
def latest_decision(folder):
 try:
  db=open_database(folder)
  try:return db.execute('SELECT max(t) FROM decisions').fetchone()[0]
  finally:db.close()
 except (OSError,ValueError):return None
def three_on_time(folder,after):
 try:
  db=open_database(folder)
  try:rows=db.execute('SELECT t,payload FROM decisions WHERE t>? ORDER BY t',(after or 0,)).fetchall()
  finally:db.close()
  streak=0;previous=None
  for t,payload in rows:
   a=json.loads(zlib.decompress(payload));valid=bool(a.get('on_time')) and len(a.get('predictions',{}))==33
   streak=(streak+1 if previous is not None and t-previous==60000 else 1) if valid else 0;previous=t
   if streak>=3:return True
  return False
 except (OSError,ValueError,TypeError,KeyError):return False

class Probe(guard4b.Probe):
 def read(self):
  sample=super().read();sample['alerts'].extend('telemetry_gap_'+w for w in sample.get('warnings',[]))
  try:
   p=json.loads((self.live/'paper_state/panel.json').read_text());current=(p['missed'],p['reconnects'])
   if any(type(x) is not int or x<0 for x in current):raise ValueError('invalid counters')
   if hasattr(self,'previous') and self.previous!=current:sample['alerts'].append('legacy_operational_counter_changed')
   self.previous=current
  except (OSError,ValueError,TypeError,KeyError):sample['alerts'].append('legacy_operational_counters_unavailable')
  return sample

def dashboard_audit(folder):
 path=folder/'DASHBOARD_ISOLATION.json'
 if path.exists():return True
 try:p=subprocess.run([str(PY),'-I','-B',str(HERE/'audit_pilot_dashboard.py'),str(folder)],cwd=ROOT,stdin=subprocess.DEVNULL,timeout=30)
 except (OSError,subprocess.TimeoutExpired):return False
 return p.returncode==0 and path.is_file()

def child_session(folder,state,session_number):
 before=latest_decision(folder);cmd=[str(PY),'-I','-B',str(HERE/'pilot_entry.py'),'run','--folder',str(folder)];env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1');p=subprocess.Popen(cmd,cwd=ROOT,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True,bufsize=0);ident=guard4b.identity(p.pid)
 if not ident:raise RuntimeError('pilot child identity unavailable')
 p.birth=ident['ticks'];state.update(status='pilot_preparing',child_pid=p.pid,child_start_ticks=p.birth,session=session_number);write(state)
 selector=selectors.DefaultSelector();selector.register(p.stdout,selectors.EVENT_READ);probe=Probe(ROOT,EX);gate=PrepGate();ready=False;audited=False;last_audit=0.;buffer=b''
 try:
  while p.poll() is None:
   for key,_ in selector.select(timeout=2):
    chunk=os.read(key.fd,65536)
    if not chunk:selector.unregister(key.fileobj);continue
    buffer+=chunk
    while b'\n' in buffer:
     line,buffer=buffer.split(b'\n',1);print(line.decode('utf-8','replace'),flush=True)
     try:event=json.loads(line)
     except (ValueError,TypeError):continue
     if event.get('stage')=='pilot_models_ready' and event.get('pid')==p.pid:ready=True
   sample=probe.read()
   for action in gate.update(sample['alerts'],ready):
    if action=='pause':guard4b._signal_owned(p,signal.SIGSTOP)
    elif action=='resume':guard4b._signal_owned(p,signal.SIGCONT)
    elif action=='go':state.update(status='isolated_pilot_running',child_pid=p.pid);write(state);p.stdin.write(b'GO\n');p.stdin.flush();p.stdin.close()
   if gate.live and session_number==1 and not audited and time.monotonic()-last_audit>60 and three_on_time(folder,before):
    last_audit=time.monotonic();audited=dashboard_audit(folder)
  code=p.wait()
 except BaseException:
  if gate.paused and p.poll() is None:guard4b._signal_owned(p,signal.SIGCONT)
  if not gate.live and p.poll() is None:
   if p.stdin and not p.stdin.closed:p.stdin.close()
   guard4b._signal_owned(p,signal.SIGTERM)
  raise
 finally:selector.close()
 if code!=0:raise RuntimeError('isolated pilot process exited '+str(code))
 if not gate.live or not three_on_time(folder,before):raise RuntimeError('pilot session did not reach three consecutive on-time joint minutes')
 if session_number==1 and not (folder/'DASHBOARD_ISOLATION.json').is_file():raise RuntimeError('pilot dashboard isolation evidence missing')
 summaries=[]
 for path in folder.glob('session_summary_*.json'):
  v=json.loads(path.read_text())
  if v.get('pid')==p.pid:summaries.append(v)
 if len(summaries)!=1 or summaries[0].get('status')!='pilot_drained' or summaries[0].get('faulted'):raise RuntimeError('pilot did not drain cleanly')
 return p.pid

def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 os.umask(0o077);STATE.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 with (STATE.parent/'supervisor.lock').open('a+') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);state=json.loads(STATE.read_text()) if STATE.exists() else {'scope':'isolated_pilot_only','completed_sessions':[]}
  while True:
   try:check();break
   except (OSError,ValueError,TypeError,KeyError) as exc:
    state.update(status='waiting_for_pilot_prerequisites',reason=str(exc),supervisor_pid=os.getpid());write(state);print('Pilot waiting:',str(exc),flush=True);time.sleep(30)
  if state.get('child_pid'):
   ident=guard4b.identity(state['child_pid'])
   if ident and ident['ticks']==state.get('child_start_ticks') and ident['state'] not in ('Z','X'):
    state.update(status='existing_pilot_requires_recovery_review',reason='existing child preserved; no duplicate launched');write(state);raise RuntimeError('existing pilot process must be reconciled before resuming')
  if not state.get('folder'):
   from pilot_entry import prepare
   folder=prepare();state.update(folder=str(folder),supervisor_pid=os.getpid());write(state)
  else:folder=Path(state['folder'])
  try:
   while len(state['completed_sessions'])<2:
    n=len(state['completed_sessions'])+1;pid=child_session(folder,state,n);state['completed_sessions'].append(pid);state.update(status='pilot_session_complete',child_pid=None,child_start_ticks=None);write(state)
   state.update(status='pilot_sessions_complete_assessing',child_pid=None,child_start_ticks=None);write(state)
   env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1');assessment=subprocess.run([str(PY),'-I','-B',str(HERE/'guarded_followup.py'),'assess_current_pilot'],cwd=ROOT,env=env,stdin=subprocess.DEVNULL)
   if assessment.returncode or not (folder/'PILOT_LOCAL_ASSESSMENT.json').is_file():raise RuntimeError('independent pilot assessment failed')
   state.update(status='pilot_locally_assessed_production_blocked',reason='production writer, full inventory and final operational verification remain required');write(state)
  except BaseException as exc:
   state.update(status='pilot_stopped_for_review',reason=str(exc));write(state);raise
if __name__=='__main__':main()
