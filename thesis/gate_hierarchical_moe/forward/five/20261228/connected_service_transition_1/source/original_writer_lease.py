"""Synthetic exclusive-writer lease; production acquisition is disabled.

This module never stops or starts a service and does not authorize retirement or
publisher migration. No authenticated production authorization provider exists
yet, so this module cannot acquire the live original writer lock.
"""
import fcntl,os,stat
from pathlib import Path
from flock_ownership import held
ROOT=Path(__file__).resolve().parents[1]

class OriginalWriterLease:
 def __init__(self,path,verify_before,verify_after):
  path=Path(path).absolute()
  synthetic=ROOT/'tmp/synthetic'
  if synthetic not in path.parents or path.resolve()!=path or path.is_symlink() or path.name!='writer.lock' or not callable(verify_before) or not callable(verify_after):raise ValueError('only synthetic lease scope is enabled')
  if verify_before() is not True:raise ValueError('retirement or authorization unconfirmed before lease')
  fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW);self.file=os.fdopen(fd,'r');self.path=path;self.pid=os.getpid()
  try:
   info=os.fstat(fd)
   if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_nlink!=1:raise ValueError('unsafe writer lock identity')
   self.identity=(info.st_dev,info.st_ino);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   if not self.assert_owner() or verify_after(self) is not True:raise ValueError('retirement, authorization or ownership changed during acquisition')
  except BaseException:self.file.close();raise
 def assert_owner(self):return held(self.path,self.file,self.identity,self.pid)
 def close(self):self.file.close()

def acquire_original(authorized):
 """Fail closed until an actual production authority is implemented."""
 if not callable(authorized):raise ValueError('fresh handover authorization check required')
 raise RuntimeError('production lease disabled: authenticated publisher and handover authority not implemented')
