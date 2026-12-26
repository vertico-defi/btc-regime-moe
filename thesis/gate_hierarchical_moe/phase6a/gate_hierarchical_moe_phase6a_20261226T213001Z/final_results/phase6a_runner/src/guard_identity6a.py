"""Verify live guard process, owned worker group and actual singleton lock."""
import fcntl,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));import guard4b as g,scope6a

def guarded():
 try:
  pid=int(os.environ.get('PHASE6A_GUARD_PID','0'));ticks=int(os.environ.get('PHASE6A_GUARD_TICKS','0'));fd=int(os.environ.get('PHASE6A_LOCK_FD','-1'));a=g.identity(pid);b=g.identity(os.getpid());fixture=scope6a.fixture(ROOT)
  if not a or not b or a['ticks']!=ticks or fd<3:return False
  recovery=os.environ.get('PHASE6A_RECOVERY_DELEGATE_PID');inspection=os.environ.get('PHASE6A_INSPECT_DELEGATE_PID');fixture_pid=os.environ.get('PHASE6A_FIXTURE_DELEGATE_PID')
  if sum(x is not None for x in (recovery,inspection))>1:return False
  if fixture:
   if fixture_pid is None:return False
   fp=int(fixture_pid);owner=g.identity(fp)
   if not owner or owner['parent']!=pid or owner['session']!=fp or owner['group']!=fp:return False
   if recovery is None and inspection is None:
    if b['pid']!=fp or Path(sys.argv[0]).resolve()!=HERE/'fixture_worker6a.py':return False
   else:
    delegate=int(recovery if recovery is not None else inspection);mid=g.identity(delegate);expected=HERE/('recovery_worker6a.py' if recovery is not None else 'supervisor6a.py')
    if delegate!=fp or not mid or b['parent']!=fp or b['session']!=fp or b['group']!=fp or Path(sys.argv[0]).resolve()!=expected:return False
  elif fixture_pid is not None:return False
  elif recovery is None and inspection is None:
   if b['parent']!=pid or b['session']!=b['pid'] or b['group']!=b['pid']:return False
  else:
   expected=HERE/('recovery_worker6a.py' if recovery is not None else 'supervisor6a.py');worker=int(recovery if recovery is not None else inspection);owner=g.identity(worker)
   if Path(sys.argv[0]).resolve()!=expected or not owner or b['parent']!=worker or owner['parent']!=pid or owner['session']!=worker or owner['group']!=worker or b['session']!=worker or b['group']!=worker:return False
  x=os.fstat(fd);y=(scope6a.production_root(ROOT)/'guard.lock').stat(follow_symlinks=False)
  if (x.st_dev,x.st_ino)!=(y.st_dev,y.st_ino):return False
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);return True
 except (OSError,ValueError):return False
