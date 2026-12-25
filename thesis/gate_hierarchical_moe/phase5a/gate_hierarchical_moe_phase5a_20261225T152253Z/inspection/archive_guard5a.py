"""Run the inspector addendum archive verifier under the existing guard."""
import fcntl,signal,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import guard4b as g
import supervisor5a as original

def main():
 if ROOT!=original.ROOT or Path(sys.executable).resolve()!=original.PYTHON.resolve():raise ValueError('unexpected root or interpreter')
 if not original._budget_valid(ROOT):raise RuntimeError('invalid protected disk budget')
 with g._open(ROOT/'guard.lock') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:raise RuntimeError('another Phase 5A worker owns the guard')
  stop=[]
  def stopped(signum,frame):stop.append(signum)
  signal.signal(signal.SIGTERM,stopped);signal.signal(signal.SIGINT,stopped)
  io=g._idle_io();args=[str(original.PYTHON),'-I','-B',str(HERE/'archive_worker5a.py')]
  return g.monitor(original.StrictProbe(ROOT,ROOT.parent),g.Journal(ROOT,'inspection_archive',bool(io)),lambda:original._launch(args,ROOT/'phase5a_runner',lock.fileno(),io),lambda:bool(stop))

if __name__=='__main__':raise SystemExit(main())
