"""Durable, limited verification queue. It never launches a live pilot."""
import ctypes,fcntl,hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python';STATE=ROOT/'followup_queue.json'
STAGES=(('parity_integrated6a_target','PARTIAL_INTEGRATED6A_TARGET_PARITY.json','pass_sampled_connected_6a_target_parity','thin_path.py'),('parity_1e_clock','PARTIAL_1E_FULL_CLOCK.json','pass_1e_full_clock_formula_reconciliation','regime1e.py'),('parity_crossed_targets','PARTIAL_CROSSED_TARGETS.json','pass_sampled_crossed_threshold_parity','crossed.py'),('test_suite_receipt',None,None,None),('publish_progress_v4',None,None,None))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(value):
 tmp=STATE.with_name(STATE.name+'.tmp');fd=os.open(tmp,os.O_CREAT|os.O_TRUNC|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(value,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(tmp,STATE)
def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 os.umask(0o077);lock=(ROOT/'followup_queue.lock').open('a+')
 try:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);state=json.loads(STATE.read_text()) if STATE.exists() else {'status':'waiting_for_guard','completed':[],'scope':'offline verification and sanitized progress publication only'};state.update(status='waiting_for_guard',pid=os.getpid());save(state)
  print('Waiting for the existing synthetic rehearsal guard; no live service will be started.',flush=True)
  with (ROOT/'guard.lock').open('a+') as guard:fcntl.flock(guard,fcntl.LOCK_EX);fcntl.flock(guard,fcntl.LOCK_UN)
  for task,name,expected,adapter in STAGES:
   if task in state['completed']:continue
   if name:
    receipt=ROOT/'receipts'/name
    if receipt.exists():
     v=json.loads(receipt.read_text())
     if v.get('status')!=expected or v.get('adapter_sha256')!=sha(ROOT/'src'/adapter):raise ValueError('existing receipt is incompatible: '+name)
     state['completed'].append(task);save(state);continue
   state.update(status='running',task=task);save(state);print('Starting',task,flush=True);parent=os.getpid()
   def child():
    if ctypes.CDLL(None,use_errno=True).prctl(1,15,0,0,0)!=0 or os.getppid()!=parent:os._exit(125)
   env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1');p=subprocess.Popen([str(PY),'-I','-B',str(ROOT/'src/guarded_followup.py'),task],cwd=ROOT,env=env,stdin=subprocess.DEVNULL,preexec_fn=child);code=p.wait()
   if code:
    state.update(status='failed' if task!='publish_progress_v4' else 'publication_pending',task=task,returncode=code);save(state);raise SystemExit(code)
   if name:
    if not receipt.exists():raise ValueError('stage did not create its receipt: '+name)
    v=json.loads(receipt.read_text())
    if v.get('status')!=expected or v.get('adapter_sha256')!=sha(ROOT/'src'/adapter):raise ValueError('stage receipt failed verification: '+name)
   state['completed'].append(task);state.update(status='progress',task=task,returncode=0);save(state)
  state.update(status='offline_queue_finished_live_still_blocked',task=None);save(state);print('Offline follow-up finished; pilot and production remain blocked pending full verification.',flush=True)
 finally:lock.close()
if __name__=='__main__':main()
