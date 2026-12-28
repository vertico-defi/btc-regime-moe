"""Guarded synthetic timing of fast ownership and background evidence checks."""
import concurrent.futures,hashlib,json,os,statistics,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent
sys.path.insert(0,str(HERE));sys.path.append(str(EX/'gate_moe_forward_expanded/src'))
import guard4b
from clock_guard import ClockProbe
from production_lifecycle import LifecycleCore
from test_production_lifecycle import Tests as Fixture

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def timed(fn):
 start=time.perf_counter_ns();result=fn();return result,(time.perf_counter_ns()-start)/1e6
def main():
 py=EX/'macrohft_benchmark/.venv311/bin/python'
 if Path(sys.executable).resolve()!=py.resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
 os.umask(0o077);probe=ClockProbe(ROOT,EX)
 for _ in range(3):
  sample=probe.read()
  if sample['alerts'] or sample['warnings']:raise RuntimeError('resource guard requires timing to wait')
  time.sleep(2)
 fixture=Fixture();fixture.setUp()
 try:
  life=LifecycleCore(fixture.evidence,fixture.panel,guard4b.identity);fast=[];slow=[];period_overruns=0;slow_overlap=0;target=time.monotonic();next_guard=target;next_slow=target;pending=None
  with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
   for _ in range(300):
    now=time.monotonic()
    if now>=next_guard:
     sample=probe.read();next_guard=time.monotonic()+2
     if sample['alerts'] or sample['warnings']:raise RuntimeError('resource guard interrupted timing')
    now=time.monotonic()
    if now>=next_slow:
     if pending is not None:
      if not pending.done():slow_overlap+=1
      else:
       ok,ms=pending.result();slow.append(ms)
       if ok is not True:raise RuntimeError('synthetic retirement evidence became invalid')
       pending=None
     if pending is None:pending=pool.submit(timed,fixture.evidence.slow)
     next_slow=now+2
    now=time.monotonic()
    if now<target:time.sleep(target-now)
    ok,ms=timed(life.assert_owner);fast.append(ms)
    if ok is not True:raise RuntimeError('synthetic ownership lost')
    if time.monotonic()>target+.1:period_overruns+=1
    target+=.1
   if pending is not None:
    ok,ms=pending.result(timeout=5);slow.append(ms)
    if ok is not True:raise RuntimeError('synthetic retirement evidence became invalid')
  if not slow:raise ValueError('no slow checks measured')
  ordered=sorted(fast);slow_sorted=sorted(slow)
  names=('benchmark_production_lifecycle.py','production_lifecycle.py','service_identity.py','flock_ownership.py','final_checkpoint_identity.py','test_production_lifecycle.py')
  result={'status':'synthetic_production_lifecycle_timing_only','fast_samples':len(fast),'fast_ms':{'median':statistics.median(ordered),'p95':ordered[284],'p99':ordered[296],'max':ordered[-1]},'slow_samples':len(slow),'slow_ms':{'median':statistics.median(slow_sorted),'max':slow_sorted[-1]},'slow_checks_overlapping_next_period':slow_overlap,'clock_period_overruns':period_overruns,'source_sha256':{n:sha(HERE/n) for n in names},'limitations':['Synthetic local fixture; no real service was stopped or production transition authorized.','Performance is workload-dependent and does not establish a production deadline.','Clock-period overruns include scheduling and synchronous guard-sampling delay.']}
  dest=ROOT/('PRODUCTION_LIFECYCLE_TIMING_SYNTHETIC_'+str(time.time_ns())+'.json');fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
  with os.fdopen(fd,'w') as stream:json.dump(result,stream,sort_keys=True,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
  print(json.dumps({'receipt':str(dest),'receipt_sha256':sha(dest),**result}),flush=True)
 finally:fixture.tearDown()
if __name__=='__main__':main()
