"""Fail-closed, single-owner production supervisor; not an acceptance receipt."""
import argparse,fcntl,json,os,signal,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE))
import guard4b
from pilot_supervisor import Probe
from prep_gate import PrepGate
from production_entry import prepare,safe_folder
from production_plan import check,sha
from recovery_review import review
PY=EX/'macrohft_benchmark/.venv311/bin/python';STATE=ROOT/'runtime/supervisor.json'

def write_state(state):
 tmp=STATE.with_name(STATE.name+'.'+str(os.getpid())+'.tmp');fd=os.open(tmp,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(state,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(tmp,STATE)

def alive(pid,birth):
 ident=guard4b.identity(pid) if type(pid) is int else None
 return bool(ident and ident['ticks']==birth and ident['state'] not in ('Z','X'))

def owned_child(pid,birth,folder):
 if not alive(pid,birth):return False
 try:args=Path('/proc',str(pid),'cmdline').read_bytes().split(b'\0');args=[x.decode('utf-8') for x in args if x]
 except (OSError,UnicodeError):return False
 return args==[str(PY),'-I','-B',str(HERE/'production_entry.py'),'run','--folder',str(folder)] and alive(pid,birth)

def review_restart(folder,pilot):
 plan=folder/'production_plan.json';current=check(pilot)
 if plan.is_symlink() or json.loads(plan.read_text())!=current:raise ValueError('recovery plan changed')
 signature={'schema':'isolated_production_v1','pilot_folder':str(Path(pilot).absolute()),'production_plan_sha256':sha(plan),'roster':current['roster']}
 return review(folder,signature)

def run_worker(folder,state,stop):
 log_path=folder/'worker.log';fd=os.open(log_path,os.O_CREAT|os.O_APPEND|os.O_WRONLY|os.O_NOFOLLOW,0o600);before=os.lseek(fd,0,os.SEEK_END);env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1')
 try:p=subprocess.Popen([str(PY),'-I','-B',str(HERE/'production_entry.py'),'run','--folder',str(folder)],cwd=ROOT,env=env,stdin=subprocess.PIPE,stdout=fd,stderr=subprocess.STDOUT,start_new_session=True)
 finally:os.close(fd)
 identity=guard4b.identity(p.pid)
 if not identity:raise RuntimeError('production child identity missing')
 p.birth=identity['ticks'];state.update(status='preparing_production',child_pid=p.pid,child_start_ticks=p.birth);write_state(state);gate=PrepGate();probe=Probe(ROOT,EX);ready=False;position=before;buf=b''
 try:
  while p.poll() is None:
   with log_path.open('rb') as f:
    f.seek(position);buf+=f.read();position=f.tell()
   while b'\n' in buf:
    line,buf=buf.split(b'\n',1)
    try:event=json.loads(line)
    except (ValueError,TypeError):continue
    if event.get('stage')=='production_models_ready' and event.get('pid')==p.pid:ready=True
   for action in gate.update(probe.read()['alerts'],ready):
    if action=='pause':guard4b._signal_owned(p,signal.SIGSTOP)
    elif action=='resume':guard4b._signal_owned(p,signal.SIGCONT)
    elif action=='go':p.stdin.write(b'GO\n');p.stdin.flush();p.stdin.close();state.update(status='production_child_running');write_state(state)
   if stop:
    if gate.paused:guard4b._signal_owned(p,signal.SIGCONT)
    guard4b._signal_owned(p,signal.SIGTERM);state.update(status='controlled_drain_requested');write_state(state);break
   time.sleep(2)
  code=p.wait()
  return code,gate.live
 except BaseException:
  if gate.paused and p.poll() is None:guard4b._signal_owned(p,signal.SIGCONT)
  if not gate.live and p.poll() is None:
   if p.stdin and not p.stdin.closed:p.stdin.close()
   guard4b._signal_owned(p,signal.SIGTERM)
  raise

def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 a=argparse.ArgumentParser();a.add_argument('--pilot-folder',required=True);args=a.parse_args();os.umask(0o077);STATE.parent.mkdir(mode=0o700,parents=True,exist_ok=True);fd=os.open(STATE.parent/'supervisor.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'a+') as lock:
  if STATE.is_symlink():raise ValueError('unsafe supervisor state')
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);state=json.loads(STATE.read_text()) if STATE.exists() else {'pilot_folder':str(Path(args.pilot_folder).absolute())}
  if state['pilot_folder']!=str(Path(args.pilot_folder).absolute()):raise ValueError('supervisor pilot identity changed')
  stop=[]
  def on_stop(sig,frame):stop.append(sig)
  signal.signal(signal.SIGTERM,on_stop);signal.signal(signal.SIGINT,on_stop);state['supervisor_pid']=os.getpid()
  if alive(state.get('child_pid'),state.get('child_start_ticks')):
   if not state.get('folder') or not owned_child(state['child_pid'],state['child_start_ticks'],safe_folder(state['folder'])):raise RuntimeError('existing process identity cannot be authenticated')
   state['status']='monitoring_existing_child_without_duplication';write_state(state)
   while alive(state.get('child_pid'),state.get('child_start_ticks')) and not stop:time.sleep(2)
   if stop:return
   state.update(status='existing_child_exit_requires_review',child_pid=None,child_start_ticks=None);write_state(state)
   result=review_restart(safe_folder(state['folder']),args.pilot_folder);state.update(status='interrupted_journal_review_passed',recovery_review=result);write_state(state)
  if state.get('status') in ('existing_child_exit_requires_review','worker_exit_requires_review','controlled_stopped','controlled_drain_requested'):
   raise RuntimeError('prior production stop requires independent recovery review')
  while not stop:
   try:check(args.pilot_folder);break
   except (OSError,ValueError,TypeError,KeyError) as exc:state.update(status='waiting_for_verified_prerequisites',reason=str(exc));write_state(state);time.sleep(30)
  if stop:return
  folder=safe_folder(state['folder']) if state.get('folder') else prepare(args.pilot_folder);state['folder']=str(folder);write_state(state)
  attempts=0
  while True:
   code,was_live=run_worker(folder,state,stop);state.update(status='controlled_stopped' if stop and code==0 else 'worker_exit_requires_review',child_pid=None,child_start_ticks=None,returncode=code,was_live=was_live);write_state(state)
   if stop and code==0:return
   if stop or code==0 or not was_live or attempts>=2:raise RuntimeError('production child exit requires independent recovery review')
   result=review_restart(folder,args.pilot_folder);attempts+=1;state.update(status='interrupted_journal_review_passed',recovery_attempts=attempts,recovery_review=result);write_state(state)
   time.sleep(10)
if __name__=='__main__':main()
