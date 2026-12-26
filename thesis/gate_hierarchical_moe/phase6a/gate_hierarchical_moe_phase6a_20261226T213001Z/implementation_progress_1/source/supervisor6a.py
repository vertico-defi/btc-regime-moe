"""Guarded Phase 6A pre-production checks; production is not implemented."""
import argparse,ctypes,fcntl,json,os,signal,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];EX=ROOT.parent;KIT=HERE.parent
sys.path.insert(0,str(HERE));import guard4b as g
PYTHON=EX/'macrohft_benchmark/.venv311/bin/python'
class StrictProbe(g.Probe):
 def read(self):
  try:
   p=self.root/'space_budget.json';v=json.loads(p.read_text())
   if p.is_symlink() or v.get('schema')!='phase5c-fixed-disk-reserve-v1' or type(v.get('reserve_bytes')) is not int or v['reserve_bytes']<15032385536:raise ValueError('reserve')
  except (OSError,ValueError,TypeError):return {'alerts':['disk_budget_unverified'],'warnings':[]}
  x=super().read();x['alerts'].extend('telemetry_gap_'+w for w in x.get('warnings',[]));return x

def main():
 if ROOT.is_symlink() or ROOT.resolve()!=ROOT or ROOT.parent!=Path.home()/'TradingUni/experiments' or Path(sys.executable).resolve()!=PYTHON.resolve() or not __debug__:raise ValueError('unsafe run or interpreter')
 a=argparse.ArgumentParser();a.add_argument('command',choices=('status','test','parent-metadata','parent-manifests','parent-hmm','hmm-reconstruct','signal-audit','label-audit','scale-audit','f6-control','breakout-audit','p5c-control','p5c-ties','publish-progress'));args=a.parse_args();os.umask(0o077)
 if args.command=='status':print(json.dumps(g.current(ROOT),indent=2));return 0
 g._prepare(ROOT)
 with g._open(ROOT/'guard.lock') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);stop=[]
  def stopped(sig,frame):stop.append(sig)
  signal.signal(signal.SIGTERM,stopped);signal.signal(signal.SIGINT,stopped);io=g._idle_io();parent=os.getpid()
  def launch():
   def child():
    if ctypes.CDLL(None,use_errno=True).prctl(1,signal.SIGKILL,0,0,0)!=0 or os.getppid()!=parent:os._exit(125)
    os.nice(max(0,15-os.getpriority(os.PRIO_PROCESS,0)))
   identity=g.identity(parent)
   if not identity:raise RuntimeError('supervisor identity')
   env=dict(os.environ,PHASE6A_GUARD_PID=str(parent),PHASE6A_GUARD_TICKS=str(identity['ticks']),PHASE6A_LOCK_FD=str(lock.fileno()))
   p=subprocess.Popen([*io,str(PYTHON),'-I','-B',str(HERE/({'test':'test_worker6a.py','parent-metadata':'parent_metadata6a.py','parent-manifests':'parent_verify6a.py','parent-hmm':'hmm_parent6a.py','hmm-reconstruct':'hmm_reconstruct6a.py','signal-audit':'signal_audit6a.py','label-audit':'label_audit6a.py','scale-audit':'scales_audit6a.py','f6-control':'f6_control6a.py','breakout-audit':'breakout_audit6a.py','p5c-control':'p5c_control6a.py','p5c-ties':'tie_audit6a.py','publish-progress':'publish_progress6a.py'}[args.command]))],cwd=KIT,stdin=subprocess.DEVNULL,start_new_session=True,preexec_fn=child,env=env,pass_fds=(lock.fileno(),));info=g.identity(p.pid)
   if not info:raise RuntimeError('worker identity')
   p.birth=info['ticks'];return p
  return g.monitor(StrictProbe(ROOT,EX),g.Journal(ROOT,args.command,bool(io)),launch,lambda:bool(stop))
if __name__=='__main__':raise SystemExit(main())
