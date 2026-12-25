"""Physical guard check for synthetic unit-test processes only.

A test can be the direct owned worker of the legacy preflight guard, or a child
of the production worker executing the source-pinned test suite. This helper
never sets guard environment variables and does not change production guards.
"""
import fcntl,os
from pathlib import Path
import guard4b
ROOT=Path(__file__).resolve().parents[2]
def valid():
 try:
  sup=int(os.environ.get('PHASE4B_GUARD_PID') or os.environ.get('PHASE4A_GUARD_PID') or '0')
  parent=os.getppid();me=guard4b.identity(os.getpid());supervisor=guard4b.identity(sup)
  if not supervisor or not me or sup<=0:return False
  if os.environ.get('PHASE4B_GUARD_PID'):
   worker=guard4b.identity(parent)
   if not worker or supervisor['ticks']!=int(os.environ.get('PHASE4B_GUARD_TICKS','0')) or worker['parent']!=sup or worker['session']!=worker['pid'] or worker['group']!=worker['pid'] or me['parent']!=worker['pid'] or me['session']!=worker['pid'] or me['group']!=worker['pid']:return False
  else:
   if parent!=sup or me['parent']!=sup or me['session']!=me['pid'] or me['group']!=me['pid']:return False
  fd=os.open(ROOT/'guard.lock',os.O_RDONLY|os.O_NOFOLLOW)
  try:
   try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:return True
   else:fcntl.flock(fd,fcntl.LOCK_UN);return False
  finally:os.close(fd)
 except (OSError,ValueError,TypeError):return False
