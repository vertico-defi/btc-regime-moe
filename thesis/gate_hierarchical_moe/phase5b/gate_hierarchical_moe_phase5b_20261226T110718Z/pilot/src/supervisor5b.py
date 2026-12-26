"""Singleton, low-priority protected Phase 5B operator entry point."""
import argparse,ctypes,fcntl,json,os,re,signal,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];PRODUCTION=(Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase5b_20261226T110718Z').absolute();EX=PRODUCTION.parent;KIT=HERE.parent
sys.path.insert(0,str(HERE));import guard4b as g
PYTHON=EX/'macrohft_benchmark/.venv311/bin/python';MIN_RESERVE=10*1024**3
class StrictProbe(g.Probe):
 def read(self):
  try:
   p=self.root/'space_budget.json';v=json.loads(p.read_text())
   if p.is_symlink() or v.get('schema')!='phase5b-fixed-disk-reserve-v1' or type(v.get('reserve_bytes')) is not int or v['reserve_bytes']<MIN_RESERVE:raise ValueError('reserve')
  except (OSError,ValueError,TypeError):return {'alerts':['disk_budget_unverified'],'warnings':[]}
  x=super().read()
  for w in x.get('warnings',[]):x['alerts'].append('telemetry_gap_'+w)
  return x
def launch(args,lockfd,io):
 parent=os.getpid();identity=g.identity(parent)
 if not identity:raise RuntimeError('supervisor identity')
 def child():
  if ctypes.CDLL(None,use_errno=True).prctl(1,signal.SIGKILL,0,0,0)!=0 or os.getppid()!=parent:os._exit(125)
  os.nice(max(0,15-os.getpriority(os.PRIO_PROCESS,0)))
 env=dict(os.environ,PHASE5B_GUARD_PID=str(parent),PHASE5B_GUARD_TICKS=str(identity['ticks']),PHASE5B_LOCK_FD=str(lockfd));env.pop('PHASE4A_GUARD_PID',None);env.pop('PHASE5A_GUARD_PID',None)
 p=subprocess.Popen([*io,*args],cwd=KIT,stdin=subprocess.DEVNULL,env=env,start_new_session=True,pass_fds=(lockfd,),preexec_fn=child);info=g.identity(p.pid)
 if not info:raise RuntimeError('worker identity')
 p.birth=info['ticks'];return p
def main():
 marker=ROOT/'SYNTHETIC_ONLY';fixture=PRODUCTION/'tmp' in ROOT.parents and marker.is_file() and not marker.is_symlink() and marker.read_text()=='phase5b-synthetic-fixture-v1\n'
 if (ROOT!=PRODUCTION and not fixture) or not re.fullmatch(r'gate_hierarchical_moe_phase5b_[0-9]{8}T[0-9]{6}Z',ROOT.name) or ROOT.is_symlink() or ROOT.resolve()!=ROOT or Path(sys.executable).resolve()!=PYTHON.resolve() or not __debug__:raise ValueError('unsafe run or interpreter')
 p=argparse.ArgumentParser();p.add_argument('command',choices=('status','preflight','test','features','labels','labelaudit','featureaudit','remotecheck','legacy','resume','verify','inspect','publish-only','fixture-run'));p.add_argument('extra',nargs=argparse.REMAINDER);a=p.parse_args();os.umask(0o077)
 if os.environ.get('PHASE5B_INSPECT_DELEGATE_PID') is not None and a.command!='inspect':raise ValueError('delegated guard is restricted to read-only inspection')
 if fixture and a.command not in ('status','inspect','fixture-run'):raise ValueError('fixture command outside isolated rehearsal')
 if not fixture and a.command=='fixture-run':raise ValueError('fixture runner forbidden in production')
 if a.command=='status':
  print(json.dumps(g.current(ROOT),indent=2));return 0
 if a.command=='inspect':
  import inspect5b
  inspect5b.parse(a.extra) # Reject forbidden timestamps before any market access.
  if os.environ.get('PHASE5B_INSPECT_DELEGATE_PID') is not None:
   from context5b import Context
   Context() # Require inherited lock ownership and the protected worker ancestry.
   inspect5b.main(a.extra);return 0
  g._prepare(ROOT)
  with g._open(ROOT/'guard.lock') as lock:
   try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:raise RuntimeError('Phase 5B worker owns the resource guard; inspect when it is idle')
   stop=[]
   def stopped(sig,frame):stop.append(sig)
   signal.signal(signal.SIGTERM,stopped);signal.signal(signal.SIGINT,stopped)
   io=g._idle_io();args=[str(PYTHON),'-I','-B',str(HERE/'inspect5b.py'),*a.extra]
   return g.monitor(StrictProbe(ROOT,EX),g.Journal(ROOT,'trace',bool(io)),lambda:launch(args,lock.fileno(),io),lambda:bool(stop))
 if a.command=='fixture-run':
  if a.extra:raise ValueError('unexpected fixture arguments')
  g._prepare(ROOT)
  with g._open(ROOT/'guard.lock') as lock:
   try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:raise RuntimeError('fixture guard already owned')
   stop=[]
   def stopped(sig,frame):stop.append(sig)
   signal.signal(signal.SIGTERM,stopped);signal.signal(signal.SIGINT,stopped)
   io=g._idle_io();args=[str(PYTHON),'-I','-B',str(HERE/'fixture_worker5b.py')]
   return g.monitor(StrictProbe(ROOT,EX),g.Journal(ROOT,'fixture',bool(io)),lambda:launch(args,lock.fileno(),io),lambda:bool(stop))
 if a.command=='verify':
  if a.extra:raise ValueError('unexpected verify arguments')
  g._prepare(ROOT)
  with g._open(ROOT/'guard.lock') as lock:
   try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   except BlockingIOError:raise RuntimeError('Phase 5B worker owns the resource guard; verify when it is idle')
   stop=[]
   def stopped(sig,frame):stop.append(sig)
   signal.signal(signal.SIGTERM,stopped);signal.signal(signal.SIGINT,stopped)
   io=g._idle_io();args=[str(PYTHON),'-I','-B',str(HERE/'verify_worker5b.py')]
   return g.monitor(StrictProbe(ROOT,EX),g.Journal(ROOT,'trace',bool(io)),lambda:launch(args,lock.fileno(),io),lambda:bool(stop))
 if a.command not in ('preflight','test','features','labels','labelaudit','featureaudit','remotecheck','legacy','resume','publish-only'):raise RuntimeError('stage unavailable')
 if a.extra:raise ValueError('unexpected arguments')
 g._prepare(ROOT)
 with g._open(ROOT/'guard.lock') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:print(json.dumps({'state':'already_locked'}));return 3
  with g._open(ROOT/'logs/progress.log') as log:
   pid=os.fork()
   if pid:print(json.dumps({'state':'supervisor_spawned','supervisor_pid':pid,'task':a.command}));return 0
   os.setsid()
   with open(os.devnull,'rb') as null:os.dup2(null.fileno(),0)
   os.dup2(log.fileno(),1);os.dup2(log.fileno(),2);stop=[]
   def stopped(sig,frame):stop.append(sig)
   signal.signal(signal.SIGTERM,stopped);signal.signal(signal.SIGINT,stopped);signal.signal(signal.SIGHUP,signal.SIG_IGN)
   io=g._idle_io();args=[str(PYTHON),'-I','-B',str(HERE/({'preflight':'preflight5b.py','test':'tests5b.py','features':'features5b.py','labels':'labels5b.py','labelaudit':'labelaudit5b.py','featureaudit':'featureaudit5b.py','remotecheck':'remotecheck5b.py','legacy':'legacy5b.py','resume':'worker5b.py','publish-only':'publication_only5b.py'}[a.command]))]
   return g.monitor(StrictProbe(ROOT,EX),g.Journal(ROOT,a.command,bool(io)),lambda:launch(args,lock.fileno(),io),lambda:bool(stop))
if __name__=='__main__':raise SystemExit(main())
