"""Guard-owned Phase 4B worker; no implicit science during verify or publication."""
import fcntl,hashlib,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import guard4b as g
ROOT=HERE.parent.parent
PROTO='d371c6efd9e35d5f0f83e8b388fd958e020ab66fd6c5dd0bdf1bbd7b25feadf6'
class Context:
 def __init__(self):
  self.pid=int(os.environ.get('PHASE5A_GUARD_PID','0'));self.ticks=int(os.environ.get('PHASE5A_GUARD_TICKS','0'));self.fd=int(os.environ.get('PHASE5A_LOCK_FD','-1'))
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
 if command=='rehearsalcheck':
  import handlers5a,rehearsal5a
  lib=handlers5a.build_kernel(ROOT,ctx.guard);print(rehearsal5a.prepare(ROOT,ctx,lib),flush=True);return
 if command=='parentsmoke':
  import fixture_parent_smoke5a
  fixture_parent_smoke5a.run(ROOT,ctx);return
 if command=='bankdiagnostic':
  import bank_diagnostic5a
  bank_diagnostic5a.run(ROOT,ctx);return
 if command=='unitcheck':
  import unitcheck5a
  unitcheck5a.run(ROOT,ctx);return
 if command=='replaycheck':
  import replaycheck5a
  replaycheck5a.run(ROOT,ctx);return
 if command=='hmmstagecheck':
  import hmmstagecheck5a
  hmmstagecheck5a.run(ROOT,ctx);return
 if command=='mathcheck':
  import mathcheck5a
  mathcheck5a.run(ROOT,ctx);return
 if command=='bankcheck':
  import bankscheck5a
  bankscheck5a.run(ROOT,ctx);return
 if command=='labelcheck':
  import labelcheck5a
  labelcheck5a.run(ROOT,ctx);return
 if command=='emissioncheck':
  import emissioncheck5a
  emissioncheck5a.run(ROOT,ctx);return
 if command=='gatefitcheck':
  import gatefitcheck5a
  gatefitcheck5a.run(ROOT,ctx);return
 if command=='filtercheck':
  import filtercheck5a
  filtercheck5a.run(ROOT,ctx);return
 if command=='accountcheck':
  import inherited_accounts5a
  inherited_accounts5a.run(ROOT,ctx);return
 if command=='paritycheck':
  import inherited_parity5a
  inherited_parity5a.run(ROOT,ctx);return
 if command=='hmmfitcheck':
  import hmmfitcheck5a
  hmmfitcheck5a.run(ROOT,ctx);return
 if command=='gatecheck':
  import gatecheck5a
  gatecheck5a.run(ROOT,ctx);return
 if command=='clockcheck':
  import clock5a
  clock5a.run(ROOT,ctx);return
 if command=='controlcheck':
  import control5a
  control5a.run(ROOT,ctx);return
 if command=='kernelcheck':
  import kernelcheck5a
  kernelcheck5a.run(ROOT,ctx);return
 if command=='preflight':
  import preflight5a
  preflight5a.run(ROOT,ctx);return
 if command=='resume':
  import scheduler5a
  scheduler5a.run(ROOT,ctx);return
 if command=='verify':
  import verify5a
  verify5a.verify(ROOT,ctx);return
 if command=='publish-only':
  import publication5a
  publication5a.publish_only(ROOT,ctx);return
 if command=='inspect':
  import inspect5a
  inspect5a.inspect(ROOT,ctx,sys.argv[2:]);return
 raise ValueError('unregistered worker command')
if __name__=='__main__':main()
