"""Synthetic-only rehearsal of the legacy journal's cooperative flock."""
import fcntl,os,stat
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class FixtureLock:
 def __init__(self,path):
  p=Path(path).absolute();base=ROOT/'tmp/synthetic'
  if base not in p.parents or p.resolve()!=p or p.is_symlink() or p.name!='writer.lock':raise ValueError('synthetic writer lock required')
  fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW);self.file=os.fdopen(fd,'r')
  try:
   st=os.fstat(fd)
   if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1:raise ValueError('unsafe lock identity')
   fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);self.path=p;self.identity=(st.st_dev,st.st_ino)
  except BaseException:self.file.close();raise
 def intact(self):
  try:
   st=self.path.stat(follow_symlinks=False);held=os.fstat(self.file.fileno());return stat.S_ISREG(st.st_mode) and st.st_nlink==1 and (st.st_dev,st.st_ino)==self.identity==(held.st_dev,held.st_ino)
  except OSError:return False
 def close(self):self.file.close()
