"""Wait for offline verification, then sample owned/synthetic allocations only."""
import json,os,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));import guard4b as g
PY=EX/'macrohft_benchmark/.venv311/bin/python';STATE=ROOT/'post_storage_measure_v2.json'
def save(v):
 p=STATE.with_name(STATE.name+'.tmp');fd=os.open(p,os.O_CREAT|os.O_TRUNC|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(v,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(p,STATE)
def main():
 if Path(sys.executable).resolve()!=PY.resolve() or len(sys.argv)!=3:raise ValueError('invalid process identity')
 pid,birth=map(int,sys.argv[1:]);s={'scope':'metadata_only_not_authorization','queue_pid':os.getpid(),'prior_queue_pid':pid,'prior_birth':birth}
 while True:
  v=g.identity(pid)
  if not v or v['ticks']!=birth or v['state'] in ('Z','X'):break
  s['status']='waiting_for_offline_verification';save(s);time.sleep(30)
 if (ROOT/'receipts/OWNED_STORAGE_MEASUREMENT_V2.json').exists():s['status']='existing_measurement_requires_review';save(s);return
 s['status']='running_guarded_allocation_sampler';save(s);env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1');rc=subprocess.run([str(PY),'-I','-B',str(HERE/'guarded_more.py'),'owned_storage_monitor_v2'],cwd=ROOT,env=env,stdin=subprocess.DEVNULL).returncode;s.update(status='metadata_complete_not_authorization' if rc==0 else 'metadata_sampling_failed',returncode=rc);save(s)
 if rc:raise RuntimeError('metadata sampler failed: '+str(rc))
 print(json.dumps(s),flush=True)
if __name__=='__main__':main()
