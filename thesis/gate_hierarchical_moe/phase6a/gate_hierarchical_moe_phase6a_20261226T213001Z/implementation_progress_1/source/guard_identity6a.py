"""Verify live guard process, owned worker group and actual singleton lock."""
import fcntl,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));import guard4b as g

def guarded():
 try:
  pid=int(os.environ.get('PHASE6A_GUARD_PID','0'));ticks=int(os.environ.get('PHASE6A_GUARD_TICKS','0'));fd=int(os.environ.get('PHASE6A_LOCK_FD','-1'));a=g.identity(pid);b=g.identity(os.getpid())
  if not a or not b or a['ticks']!=ticks or fd<3 or b['parent']!=pid or b['session']!=b['pid'] or b['group']!=b['pid']:return False
  x=os.fstat(fd);y=(ROOT/'guard.lock').stat(follow_symlinks=False)
  if (x.st_dev,x.st_ino)!=(y.st_dev,y.st_ino):return False
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);return True
 except (OSError,ValueError):return False
