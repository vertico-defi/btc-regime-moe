"""Publish amended acceptance using the unchanged guard and correction journal."""
import fcntl,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import guard4b as g,supervisor5a as original
if ROOT!=original.ROOT or Path(sys.executable).resolve()!=original.PYTHON.resolve():raise ValueError('root/interpreter')
if not original._budget_valid(ROOT):raise RuntimeError('invalid fixed reserve')
with g._open(ROOT/'guard.lock') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);io=g._idle_io();args=[str(original.PYTHON),'-I','-B',str(HERE/'accept_publish.py')]
 raise SystemExit(g.monitor(original.StrictProbe(ROOT,ROOT.parent),g.Journal(HERE,'correction_acceptance_publication',bool(io)),lambda:original._launch(args,ROOT/'phase5a_runner',lock.fileno(),io),lambda:False))
