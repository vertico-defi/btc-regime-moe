"""Measure the existing fixture lifecycle check at the 100 ms clock pace.

This never controls or acquires a live-service lock. It is not production
authorization, and fixture timing cannot establish production performance.
"""
import hashlib,json,os,statistics,sys,time,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(HERE))
sys.path.append(str(ROOT.parent/'gate_moe_forward_expanded/src'))
import guard4b
from clock_guard import ClockProbe
from lifecycle_provider_fixture import SyntheticLifecycle
from ownership_lock_fixture import FixtureLock

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
 expected=(ROOT.parent/'macrohft_benchmark/.venv311/bin/python').resolve()
 if Path(sys.executable).resolve()!=expected or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
 os.umask(0o077)
 probe=ClockProbe(ROOT,ROOT.parent)
 for _ in range(3):
  sample=probe.read()
  if sample['alerts'] or sample['warnings']:raise RuntimeError('resource guard requires the benchmark to wait')
  time.sleep(2)
 folder=ROOT/'tmp/synthetic'/('lifecycle_timing_'+uuid.uuid4().hex)
 folder.mkdir(mode=0o700,parents=True)
 path=folder/'writer.lock';path.write_text('synthetic timing only\n')
 lock=FixtureLock(path)
 try:
  doc={'scope':'synthetic_only','status':'retirement_verified','lock_device':lock.identity[0],'lock_inode':lock.identity[1]}
  data=json.dumps(doc,sort_keys=True).encode();(folder/'retirement.json').write_bytes(data)
  lifecycle=SyntheticLifecycle(folder,lock,hashlib.sha256(data).hexdigest(),guard4b.identity)
  durations=[];overruns=0;target=time.monotonic();next_guard=target
  for _ in range(300):
   now=time.monotonic()
   if now>=next_guard:
    sample=probe.read();next_guard=time.monotonic()+2
    if sample['alerts'] or sample['warnings']:raise RuntimeError('resource guard interrupted the benchmark')
   now=time.monotonic()
   if now<target:time.sleep(target-now)
   before=time.perf_counter_ns()
   if not lifecycle.assert_owner():raise RuntimeError('synthetic ownership lost')
   after=time.perf_counter_ns();durations.append((after-before)/1e6)
   if time.monotonic()>target+.1:overruns+=1
   target+=.1
  ordered=sorted(durations)
  names=('benchmark_lifecycle_fixture.py','lifecycle_provider_fixture.py','ownership_lock_fixture.py','flock_ownership.py','successor_heartbeat.py')
  result={'status':'pass_synthetic_lifecycle_timing_only','samples':len(durations),'clock_period_ms':100,'duration_ms':{'median':statistics.median(ordered),'p95':ordered[284],'p99':ordered[296],'max':ordered[-1]},'clock_period_overruns':overruns,'source_sha256':{n:sha(HERE/n) for n in names},'limitations':['Measures only the existing synthetic lifecycle provider, not a production provider or the full trading loop.','Timing is workload-dependent and does not prove a future production deadline.','A clock-period overrun includes scheduling and guard-sampling delay; it is not solely ownership-check latency.']}
  path=ROOT/('LIFECYCLE_TIMING_SYNTHETIC_'+str(time.time_ns())+'.json')
  fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
  with os.fdopen(fd,'w') as stream:json.dump(result,stream,sort_keys=True,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
  print(json.dumps({'receipt':str(path),'receipt_sha256':sha(path),**result}),flush=True)
 finally:lock.close()

if __name__=='__main__':main()
