"""Exclusive original-writer lease after a separately authorized retirement.

This module never stops or starts a service and does not authorize retirement or
publisher migration. The controller must supply a fresh authenticated handover
authorization and continue monitoring service and ownership after acquisition.
"""
import fcntl,os,stat
from pathlib import Path
from flock_ownership import held
import service_identity
ROOT=Path(__file__).resolve().parents[1]

class OriginalWriterLease:
 def __init__(self,path,verify_before,verify_after):
  path=Path(path).absolute()
  original=ROOT.parent/'gate_moe_forward/paper_state/writer.lock';synthetic=ROOT/'tmp/synthetic'
  if (path!=original and synthetic not in path.parents) or path.resolve()!=path or path.is_symlink() or path.name!='writer.lock' or not callable(verify_before) or not callable(verify_after):raise ValueError('unsafe lease scope')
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
 """Use only after an independently authenticated, current handover intent.

The caller's authorization callback is checked before and after the lock is
acquired; it must also authenticate publisher resolution. This low-level API
is not an authorization provider or a production handover controller.
"""
 if not callable(authorized):raise ValueError('fresh handover authorization check required')
 project=ROOT.parent.parent;legacy=ROOT.parent/'gate_moe_forward';path=legacy/'paper_state/writer.lock';fragment=Path.home()/'.config/systemd/user/gate-moe-paper.service'
 if project!=Path.home()/'TradingUni' or legacy.resolve()!=legacy or legacy.is_symlink():raise ValueError('unexpected original workspace')
 def before():
  if authorized() is not True:return False
  state=service_identity.unit_state('gate-moe-paper.service');service_identity.check_inactive(state,'gate-moe-paper.service',True,fragment)
  return not service_identity.matching_writers(legacy,('monitor.py','paper'))
 def after(lease):
  if authorized() is not True:return False
  result=service_identity.observe_original_retired(project,lease)
  return result.get('status')=='inactive_service_and_exclusive_lock_verified_only' and result.get('owner_pid')==os.getpid()
 return OriginalWriterLease(path,before,after)
