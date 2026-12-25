"""Test a host resource guard supervising an isolated child without accessing data."""
import fcntl,sys
from pathlib import Path
here=Path(__file__).resolve().parent;root=here.parent
sys.path.insert(0,str(root/'phase5a_runner/src'))
import guard4b as g,supervisor5a as original
if root!=original.ROOT or Path(sys.executable).resolve()!=original.PYTHON.resolve():raise ValueError('root/interpreter')
if not original._budget_valid(root):raise RuntimeError('disk budget')
with g._open(root/'guard.lock') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 io=g._idle_io();launch=root/'phase5a_runner/launch.sh'
 args=['/usr/bin/unshare','--user','--map-root-user','--mount','--',str(original.PYTHON),'-I','-B',str(here/'overlay_child_probe5a.py')]
 raise SystemExit(g.monitor(original.StrictProbe(root,root.parent),g.Journal(root,'overlay_parent_probe',bool(io)),lambda:original._launch(args,root/'phase5a_runner',lock.fileno(),io),lambda:False))
