"""Run the sealed successor verifier under the unchanged host resource guard."""
import fcntl,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import guard4b as g,supervisor5a as original
if len(sys.argv)!=2 or sys.argv[1] not in ('verify','resume','publish-only'):raise ValueError('unsupported successor operation')
if ROOT!=original.ROOT or Path(sys.executable).resolve()!=original.PYTHON.resolve():raise ValueError('root/interpreter')
if not original._budget_valid(ROOT):raise RuntimeError('disk budget')
with g._open(ROOT/'guard.lock') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);io=g._idle_io()
 args=[str(original.PYTHON),'-I','-B',str(HERE/'verify_worker5a.py'),sys.argv[1]]
 raise SystemExit(g.monitor(original.StrictProbe(ROOT,ROOT.parent),g.Journal(ROOT,'successor_'+sys.argv[1],bool(io)),lambda:original._launch(args,ROOT/'phase5a_runner',lock.fileno(),io),lambda:False))
