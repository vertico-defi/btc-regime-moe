"""Guard one synthetic test while only our metadata sampler holds guard.lock."""
import ctypes,fcntl,json,os,signal,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));import guard4b as g
PY=EX/'macrohft_benchmark/.venv311/bin/python'
def argv(pid):return [x.decode('utf-8') for x in Path('/proc',str(pid),'cmdline').read_bytes().split(b'\0') if x]
def children(pid):
 return [int(x) for x in Path('/proc',str(pid),'task',str(pid),'children').read_text().split()]
def verify_metadata_only():
 state=json.loads((ROOT/'post_storage_measure_v2.json').read_text());q=state['queue_pid']
 if state.get('status')!='running_guarded_allocation_sampler' or type(q) is not int or os.stat('/proc/'+str(q)).st_uid!=os.getuid():raise ValueError('metadata queue identity mismatch')
 command=argv(q)
 if len(command)!=6 or command[1:3]!=['-I','-B'] or Path(command[3]).name!='post_storage_measure_v2.py':raise ValueError('metadata queue command mismatch')
 parents=children(q)
 if len(parents)!=1:raise ValueError('metadata guard identity mismatch')
 a=argv(parents[0]);kids=children(parents[0])
 if len(a)<2 or Path(a[-2]).name!='guarded_more.py' or a[-1]!='owned_storage_monitor_v2' or len(kids)!=1 or Path(argv(kids[0])[-1]).name!='owned_storage_monitor_v2.py':raise ValueError('another worker may be active')
 return {'queue_pid':q,'guard_pid':parents[0],'sampler_pid':kids[0]}
class StrictProbe(g.Probe):
 def read(self):
  x=super().read();x['alerts'].extend('telemetry_gap_'+w for w in x.get('warnings',[]))
  try:
   p=json.loads((self.live/'paper_state/panel.json').read_text());current=(p['missed'],p['reconnects'])
   if any(type(v) is not int or v<0 for v in current):raise ValueError('bad counters')
   if hasattr(self,'previous') and self.previous!=current:x['alerts'].append('legacy_operational_counter_changed')
   self.previous=current
  except (OSError,ValueError,TypeError,KeyError):x['alerts'].append('legacy_operational_counters_unavailable')
  return x
if Path(sys.executable).resolve()!=PY.resolve() or len(sys.argv)>2 or (len(sys.argv)==2 and sys.argv[1] not in ('compact_fast_smoke','compact_fast_driver')):raise ValueError('invalid synthetic test invocation')
task=sys.argv[1] if len(sys.argv)==2 else 'compact_fast_smoke'
os.umask(0o077);g._prepare(ROOT);identity=verify_metadata_only();print(json.dumps({'scope':'synthetic_test_alongside_metadata_only',**identity}),flush=True)
with g._open(ROOT/'compact_fast_test_guard.lock') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);stop=[]
 def stopped(sig,frame):stop.append(sig)
 signal.signal(signal.SIGTERM,stopped);signal.signal(signal.SIGINT,stopped);io=g._idle_io();parent=os.getpid()
 def launch():
  verify_metadata_only()
  def child():
   if ctypes.CDLL(None,use_errno=True).prctl(1,signal.SIGKILL,0,0,0)!=0 or os.getppid()!=parent:os._exit(125)
   os.nice(max(0,15-os.getpriority(os.PRIO_PROCESS,0)))
  env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1');p=subprocess.Popen([*io,str(PY),'-I','-B',str(HERE/(task+'.py'))],cwd=ROOT,env=env,stdin=subprocess.DEVNULL,start_new_session=True,preexec_fn=child);v=g.identity(p.pid)
  if not v:raise RuntimeError('synthetic test worker identity missing')
  p.birth=v['ticks'];return p
 journal=g.Journal(ROOT,task,bool(io));journal.prefix='compact_fast_test_'
 raise SystemExit(g.monitor(StrictProbe(ROOT,EX),journal,launch,lambda:bool(stop)))
