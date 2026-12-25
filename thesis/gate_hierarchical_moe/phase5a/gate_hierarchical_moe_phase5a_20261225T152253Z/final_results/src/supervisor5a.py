"""Detached single-worker Phase 5A resource guard and status commands."""
import argparse,ctypes,fcntl,importlib.util,json,os,signal,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import guard4b as g
ROOT=HERE.parent.parent
EX=ROOT.parent
KIT=HERE.parent
RUN='gate_hierarchical_moe_phase5a_20261225T152253Z'
PYTHON=EX/'macrohft_benchmark/.venv311/bin/python'

MIN_OUTPUT_RESERVE=10*1024**3

def _budget_valid(root):
 path=Path(root)/'space_budget.json'
 try:
  if path.is_symlink() or not path.is_file() or path.resolve()!=path:return False
  value=json.loads(path.read_text())
  return value.get('schema')=='phase5a-fixed-disk-reserve-v1' and type(value.get('reserve_bytes')) is int and value['reserve_bytes']>=MIN_OUTPUT_RESERVE and isinstance(value.get('basis'),str) and bool(value['basis'])
 except (OSError,ValueError,TypeError):return False

class StrictProbe(g.Probe):
 def read(self):
  if not _budget_valid(self.root):
   # Parent guard normally defaults a missing reserve to zero. Do not let it
   # launch a worker on unverified budget evidence.
   return {'alerts':['disk_budget_unverified'],'warnings':[]}
  sample=super().read()
  # Inability to observe swapping or pressure cannot establish safety.
  for warning in sample.get('warnings',[]):
   alert='telemetry_gap_'+warning
   if alert not in sample['alerts']:sample['alerts'].append(alert)
  return sample

def _validate_root():
 if ROOT.name!=RUN or ROOT.is_symlink() or ROOT.resolve()!=ROOT or ROOT.parent.resolve()!=EX.resolve() or KIT.resolve()!=ROOT/'phase5a_runner':raise ValueError('unsafe Phase 5A root')
 if not PYTHON.is_file() or Path(sys.executable).resolve()!=PYTHON.resolve() or not __debug__:raise ValueError('unexpected Python interpreter or disabled assertions')

def _launch(args,kit,lockfd,iohint):
 supervisor=os.getpid();pidinfo=g.identity(supervisor);prctl=ctypes.CDLL(None,use_errno=True).prctl
 if not pidinfo:raise RuntimeError('cannot identify supervisor')
 def prepare():
  if prctl(1,signal.SIGKILL,0,0,0)!=0 or os.getppid()!=supervisor:os._exit(125)
  os.nice(max(0,15-os.getpriority(os.PRIO_PROCESS,0)))
 env=dict(os.environ,PHASE5A_GUARD_PID=str(supervisor),PHASE5A_GUARD_TICKS=str(pidinfo['ticks']),PHASE5A_LOCK_FD=str(lockfd))
 env.pop('PHASE4A_GUARD_PID',None)
 p=subprocess.Popen([*iohint,*args],cwd=kit,stdin=subprocess.DEVNULL,env=env,start_new_session=True,pass_fds=(lockfd,),preexec_fn=prepare)
 info=g.identity(p.pid)
 if not info:raise RuntimeError('cannot identify owned worker')
 p.birth=info['ticks'];return p

def _available(command):
 # Fail before detachment until a genuine implementation for the requested
 # entry point exists. This prevents a false production launch.
 modules={'rehearsalcheck':'rehearsal5a','parentsmoke':'fixture_parent_smoke5a','bankdiagnostic':'bank_diagnostic5a','unitcheck':'unitcheck5a','replaycheck':'replaycheck5a','hmmstagecheck':'hmmstagecheck5a','mathcheck':'mathcheck5a','bankcheck':'bankscheck5a','labelcheck':'labelcheck5a','emissioncheck':'emissioncheck5a','gatefitcheck':'gatefitcheck5a','filtercheck':'filtercheck5a','accountcheck':'inherited_accounts5a','paritycheck':'inherited_parity5a','hmmfitcheck':'hmmfitcheck5a','gatecheck':'gatecheck5a','clockcheck':'clock5a','controlcheck':'control5a','kernelcheck':'kernelcheck5a','preflight':'preflight5a','resume':'handlers5a','verify':'verify5a','publish-only':'publication5a','inspect':'inspect5a'}
 name=modules[command];path=HERE/(name+'.py')
 if path.is_symlink() or not path.is_file() or path.resolve()!=path:raise RuntimeError('missing connected Phase 5A '+name+' implementation')
 if command=='resume':
  import handlers5a
  handlers5a.require_complete()

def start(command,extra):
 # A Git-only recovery must never dispatch the scientific stage graph.
 if command=='resume':
  status=ROOT/'phase5a_status.json'
  if status.exists():
   if status.is_symlink() or status.resolve()!=status:raise ValueError('unsafe stage status')
   if json.loads(status.read_text()).get('phase')=='SCIENCE_COMPLETE_PUBLICATION_PENDING':raise RuntimeError('science and archive complete; use publish-only for Git recovery')
 if not _budget_valid(ROOT):raise RuntimeError('missing or unsafe Phase 5A output disk budget')
 _available(command);g._prepare(ROOT)
 with g._open(ROOT/'guard.lock') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:
   print(json.dumps({'state':'already_locked','last':g.current(ROOT)}));return 3
  args=[str(PYTHON),'-I','-B',str(HERE/'worker5a.py'),command,*extra]
  if command=='inspect':
   io=g._idle_io();return g.monitor(StrictProbe(ROOT,EX),g.Journal(ROOT,'trace',bool(io)),lambda:_launch(args,KIT,lock.fileno(),io),lambda:False)
  with g._open(ROOT/'logs/progress.log') as log:
   pid=os.fork()
   if pid:
    print(json.dumps({'state':'supervisor_spawned','supervisor_pid':pid,'task':command,'status':str(ROOT/'operational.json')}));return 0
   os.setsid()
   with open(os.devnull,'rb') as null:os.dup2(null.fileno(),0)
   os.dup2(log.fileno(),1);os.dup2(log.fileno(),2);os.chdir(KIT);stop=[]
   def stopped(signum,frame):stop.append(signum)
   signal.signal(signal.SIGTERM,stopped);signal.signal(signal.SIGINT,stopped);signal.signal(signal.SIGHUP,signal.SIG_IGN)
   io=g._idle_io();return g.monitor(StrictProbe(ROOT,EX),g.Journal(ROOT,command,bool(io)),lambda:_launch(args,KIT,lock.fileno(),io),lambda:bool(stop))

def main():
 _validate_root();p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=('status','rehearsalcheck','parentsmoke','bankdiagnostic','unitcheck','replaycheck','hmmstagecheck','mathcheck','bankcheck','labelcheck','emissioncheck','gatefitcheck','filtercheck','accountcheck','paritycheck','hmmfitcheck','gatecheck','clockcheck','controlcheck','kernelcheck','preflight','resume','verify','publish-only','inspect'));p.add_argument('extra',nargs=argparse.REMAINDER);a=p.parse_args()
 if a.extra and a.command!='inspect':p.error('only inspect takes additional arguments')
 os.umask(0o077);sys.dont_write_bytecode=True
 os.environ.update(OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',ARROW_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1',BLIS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',CUDA_VISIBLE_DEVICES='',PYTHONNOUSERSITE='1')
 for name in ('PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE'):os.environ.pop(name,None)
 if a.command=='status':
  state=g.current(ROOT)
  for n in ('phase5a_status','SCIENCE_COMPLETE','ARCHIVE_VERIFIED','GITHUB_VERIFIED','PHASE5A_COMPLETE'):
   f=ROOT/(n+'.json')
   if f.exists():
    if f.is_symlink() or f.resolve()!=f:raise ValueError('unsafe status file')
    state[n]=json.loads(f.read_text())
  print(json.dumps(state,indent=2));return 0
 return start(a.command,a.extra)
if __name__=='__main__':raise SystemExit(main())
