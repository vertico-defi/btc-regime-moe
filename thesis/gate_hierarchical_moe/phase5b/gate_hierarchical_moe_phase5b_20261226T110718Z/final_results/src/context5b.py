"""Verify physical ownership by the singleton guarded supervisor."""
import fcntl,os,sys
from pathlib import Path
import guard4b as g
ROOT=Path(__file__).resolve().parents[2]
class Context:
 def __init__(self):
  self.pid=int(os.environ.get('PHASE5B_GUARD_PID','0'));self.ticks=int(os.environ.get('PHASE5B_GUARD_TICKS','0'));self.fd=int(os.environ.get('PHASE5B_LOCK_FD','-1'))
  if not self.guard():raise RuntimeError('worker lacks physical guard ownership')
 def guard(self):
  if self.pid<=0 or self.fd<3:return False
  a=g.identity(self.pid);b=g.identity(os.getpid())
  if not a or not b or a['ticks']!=self.ticks:return False
  inspect=os.environ.get('PHASE5B_INSPECT_DELEGATE_PID');recovery=os.environ.get('PHASE5B_RECOVERY_DELEGATE_PID')
  if inspect is not None and recovery is not None:return False
  if recovery is not None and Path(sys.argv[0]).resolve()!=Path(__file__).resolve().parent/'recovery_worker5b.py':return False
  delegate=inspect if inspect is not None else recovery
  if delegate is None:
   if os.getppid()!=self.pid or b['parent']!=self.pid or b['session']!=b['pid'] or b['group']!=b['pid']:return False
  else:
   try:worker=int(delegate)
   except ValueError:return False
   owner=g.identity(worker)
   if not owner or os.getppid()!=worker or b['parent']!=worker or owner['parent']!=self.pid or owner['session']!=worker or owner['group']!=worker or b['session']!=worker or b['group']!=worker:return False
  try:
   x=os.fstat(self.fd);y=(ROOT/'guard.lock').stat(follow_symlinks=False)
   if (x.st_dev,x.st_ino)!=(y.st_dev,y.st_ino):return False
   fcntl.flock(self.fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except (OSError,ValueError):return False
  return True
