"""Guard-owned launcher for Phase 5C's currently implemented checks."""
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
def launch(args,lockfd,io):
 parent=os.getpid();identity=g.identity(parent)
 if not identity:raise RuntimeError('supervisor identity')
 def child():
  if ctypes.CDLL(None,use_errno=True).prctl(1,signal.SIGKILL,0,0,0)!=0 or os.getppid()!=parent:os._exit(125)
  os.nice(max(0,15-os.getpriority(os.PRIO_PROCESS,0)))
 env=dict(os.environ,PHASE5C_GUARD_PID=str(parent),PHASE5C_GUARD_TICKS=str(identity['ticks']),PHASE5C_LOCK_FD=str(lockfd))
 p=subprocess.Popen([*io,*args],cwd=KIT,stdin=subprocess.DEVNULL,env=env,start_new_session=True,pass_fds=(lockfd,),preexec_fn=child);info=g.identity(p.pid)
 if not info:raise RuntimeError('worker identity')
 p.birth=info['ticks'];return p
def main():
 if ROOT.is_symlink() or ROOT.resolve()!=ROOT or ROOT.parent!=Path.home()/'TradingUni/experiments' or Path(sys.executable).resolve()!=PYTHON.resolve() or not __debug__:raise ValueError('unsafe run or interpreter')
 a=argparse.ArgumentParser();a.add_argument('command',choices=('status','parent-audit','parent-accounts','parent-grid','inspect','inspect-verify','positive-control','trade-control','test','synthetic-replay','synthetic-e2e','start','resume'));a.add_argument('--fold',type=int,choices=(1,2,3));args,extra=a.parse_known_args();os.umask(0o077)
 if args.command=='inspect':
  import inspect5c
  inspect5c.parse(extra)
 elif extra:raise ValueError('unexpected arguments')
 if os.environ.get('PHASE5C_INSPECT_DELEGATE_PID') is not None:
  if args.command!='inspect':raise ValueError('inspection delegate may only inspect')
  import parent_audit5c as auth
  if not auth.guarded():raise RuntimeError('invalid inspection guard delegation')
  inspect5c.main(extra);return 0
 if (args.command=='parent-grid')!=(args.fold is not None):raise ValueError('parent-grid requires exactly one fold')
 if args.command=='status':print(json.dumps(g.current(ROOT),indent=2));return 0
 if args.command=='start':
  g._prepare(ROOT)
  with g._open(ROOT/'start.lock') as startlock:
   fcntl.flock(startlock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   current=g.current(ROOT)
   if current.get('supervisor_present') or current.get('worker_present'):raise RuntimeError('a guarded Phase 5C process is already running')
   log=g._open(ROOT/'logs/detached-supervisor.log');p=subprocess.Popen([str(PYTHON),'-I','-B',str(HERE/'supervisor5c.py'),'resume'],cwd=KIT,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,close_fds=True);print(json.dumps({'status':'detached_supervisor_started','supervisor_pid':p.pid,'log':str(ROOT/'logs/detached-supervisor.log')}),flush=True);return 0
 g._prepare(ROOT)
 with g._open(ROOT/'guard.lock') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);stop=[]
  def stopped(sig,frame):stop.append(sig)
  signal.signal(signal.SIGTERM,stopped);signal.signal(signal.SIGINT,stopped);io=g._idle_io();worker={'parent-audit':'parent_audit5c.py','parent-accounts':'parent_accounts5c.py','parent-grid':'parent_grid5c.py','inspect':'inspect5c.py','inspect-verify':'inspect_verify5c.py','positive-control':'positive_controls5c.py','trade-control':'trade_controls5c.py','test':'tests5c.py','synthetic-replay':'synthetic_replay5c.py','synthetic-e2e':'rehearsal_worker5c.py','resume':'run_worker5c.py'}[args.command];cmd=[str(PYTHON),'-I','-B',str(HERE/worker)]+([str(args.fold)] if args.fold is not None else [])+(extra if args.command=='inspect' else [])
  return g.monitor(StrictProbe(ROOT,EX),g.Journal(ROOT,args.command,bool(io)),lambda:launch(cmd,lock.fileno(),io),lambda:bool(stop))
if __name__=='__main__':raise SystemExit(main())
