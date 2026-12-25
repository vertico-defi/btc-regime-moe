"""Guard-owned Phase 4B worker; no implicit science during verify or publication."""
import fcntl,hashlib,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import guard4b as g
ROOT=HERE.parent.parent
PROTO='cd1f4fa0808d5d5cd03ec47d8f9def6758f9be8e323335086522558494e23e0c'
class Context:
 def __init__(self):
  self.pid=int(os.environ.get('PHASE4B_GUARD_PID','0'));self.ticks=int(os.environ.get('PHASE4B_GUARD_TICKS','0'));self.fd=int(os.environ.get('PHASE4B_LOCK_FD','-1'))
  if not self.guard():raise RuntimeError('worker is not protected by its owning supervisor')
 def guard(self):
  if self.pid<=0 or self.fd<3 or os.getppid()!=self.pid:return False
  supervisor=g.identity(self.pid);worker=g.identity(os.getpid())
  if not supervisor or not worker or supervisor['ticks']!=self.ticks or worker['parent']!=self.pid or worker['session']!=worker['pid'] or worker['group']!=worker['pid']:return False
  try:
   a=os.fstat(self.fd);b=(ROOT/'guard.lock').stat(follow_symlinks=False)
   if (a.st_dev,a.st_ino)!=(b.st_dev,b.st_ino):return False
   fcntl.flock(self.fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except (OSError,ValueError):return False
  return True

def main():
 if not __debug__ or ROOT.is_symlink() or ROOT.resolve()!=ROOT or hashlib.sha256((ROOT/'PROTOCOL.md').read_bytes()).hexdigest()!=PROTO:raise RuntimeError('workspace or protocol identity')
 ctx=Context()
 # Configure numerical libraries only in the actual protected worker.
 import torch,pyarrow
 torch.set_num_threads(1);torch.set_num_interop_threads(1);torch.use_deterministic_algorithms(True)
 pyarrow.set_cpu_count(1);pyarrow.set_io_thread_count(1)
 if torch.get_num_threads()!=1 or pyarrow.cpu_count()!=1 or pyarrow.io_thread_count()!=1:raise RuntimeError('numerical thread limits not enforced')
 if len(sys.argv)<2:raise ValueError('missing worker command')
 command=sys.argv[1]
 if command=='resume':
  import scheduler4b
  scheduler4b.run(ROOT,ctx);return
 if command=='verify':
  import verify4b
  verify4b.verify(ROOT,ctx);return
 if command=='publish-only':
  import publication4b
  publication4b.publish_only(ROOT,ctx);return
 if command=='inspect':
  import inspect4b
  inspect4b.inspect(ROOT,ctx,sys.argv[2:]);return
 raise ValueError('unregistered worker command')
if __name__=='__main__':main()
