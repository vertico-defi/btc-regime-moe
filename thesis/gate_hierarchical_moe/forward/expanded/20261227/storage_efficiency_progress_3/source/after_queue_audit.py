"""Wait for the offline queue, then audit the finished synthetic rehearsal."""
import ctypes,fcntl,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'
def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 os.umask(0o077)
 with (ROOT/'followup_queue.lock').open('a+') as lock:fcntl.flock(lock,fcntl.LOCK_EX);fcntl.flock(lock,fcntl.LOCK_UN)
 if not (ROOT/'receipts/PARTIAL_1000_STRESS_REVISED.json').is_file():raise RuntimeError('no completed revised synthetic rehearsal')
 parent=os.getpid()
 def child():
  if ctypes.CDLL(None,use_errno=True).prctl(1,15,0,0,0)!=0 or os.getppid()!=parent:os._exit(125)
 env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1');p=subprocess.Popen([str(PY),'-I','-B',str(ROOT/'src/guarded_followup.py'),'audit_rehearsal'],cwd=ROOT,env=env,stdin=subprocess.DEVNULL,preexec_fn=child);raise SystemExit(p.wait())
if __name__=='__main__':main()
