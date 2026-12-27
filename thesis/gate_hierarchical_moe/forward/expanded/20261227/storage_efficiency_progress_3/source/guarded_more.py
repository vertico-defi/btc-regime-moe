"""Run synthetic tests only under the inherited process-identity guard."""
import ctypes,fcntl,json,os,signal,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));import guard4b as g
PY=EX/'macrohft_benchmark/.venv311/bin/python'
if Path(sys.executable).resolve()!=PY.resolve():raise RuntimeError('wrong interpreter')
if len(sys.argv)>2 or (len(sys.argv)==2 and sys.argv[1] not in ('audit_rehearsal','audit_cohort_load','recovery_test_driver','storage_benchmark','storage_benchmark_v2','storage_pilot_projection','storage_log_benchmark','checkpoint_benchmark','independent_storage_audit','verify_codec_amendment','owned_storage_monitor','owned_storage_monitor_v2','audit_compact_load','audit_compact_fast_load','decision_codec_benchmark','wal_benchmark','compact_recovery_test_driver','assess_current_pilot','historical_subset_evidence','parity6a','parity_6a_calls','segment_6a','segment_reference','parity_hmm','parity_features','parity_features_v2','parity_reference','parity_connected','parity_economic','parity_integrated81','parity_integrated213','parity_integrated447','parity_integrated621','parity_integrated6a_target','parity_1e_clock','parity_crossed_targets','parity_4a','parity_crossed','parity_phase2','parity_phase3more','parity_3d','parity_1ef','parity_1ef_diagonal','parity_1e_full','parity_early','diagnose_early','auth_early','inspect_early','bench_candidate','bench_candidate_v2','test_suite_receipt','stress_initial','stress_1000','stress_revised','stress_revised_smoke','smoke_cohorts','stress_cohorts','publish_progress','publish_progress_v2','publish_progress_v3','publish_progress_v4','publish_progress_v5')):raise ValueError('unsupported guarded task')
task=sys.argv[1] if len(sys.argv)==2 else 'synthetic_tests'
os.umask(0o077);g._prepare(ROOT)
class StrictProbe(g.Probe):
 def read(self):
  x=super().read();x['alerts'].extend('telemetry_gap_'+w for w in x.get('warnings',[]))
  try:
   panel=json.loads((self.live/'paper_state/panel.json').read_text());current=(panel['missed'],panel['reconnects'])
   if any(type(v) is not int or v<0 for v in current):raise ValueError('invalid operational counters')
   prior=getattr(self,'prior_operational_counters',None)
   if prior is not None and current!=prior:x['alerts'].append('legacy_operational_counter_changed')
   self.prior_operational_counters=current;x['legacy_missed_slots'],x['legacy_reconnects']=current
  except (OSError,ValueError,TypeError,KeyError):x['alerts'].append('legacy_operational_counters_unavailable')
  return x
with g._open(ROOT/'guard.lock') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);stop=[]
 def stopped(sig,frame):stop.append(sig)
 signal.signal(signal.SIGTERM,stopped);signal.signal(signal.SIGINT,stopped);io=g._idle_io();parent=os.getpid()
 def launch():
  def child():
   if ctypes.CDLL(None,use_errno=True).prctl(1,signal.SIGKILL,0,0,0)!=0 or os.getppid()!=parent:os._exit(125)
   os.nice(max(0,15-os.getpriority(os.PRIO_PROCESS,0)))
  env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1')
  args=['-m','unittest','discover','-s',str(ROOT/'tests'),'-v'] if task=='synthetic_tests' else [str(HERE/(task+'.py'))]
  p=subprocess.Popen([*io,str(PY),'-I','-B',*args],cwd=ROOT,env=env,stdin=subprocess.DEVNULL,start_new_session=True,preexec_fn=child)
  info=g.identity(p.pid)
  if not info:raise RuntimeError('worker identity missing')
  p.birth=info['ticks'];return p
 raise SystemExit(g.monitor(StrictProbe(ROOT,EX),g.Journal(ROOT,task,bool(io)),launch,lambda:bool(stop)))
