"""Offline-only follow-up: audit the synthetic load and rerun guarded tests."""
import json,os,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));import guard4b
PY=EX/'macrohft_benchmark/.venv311/bin/python';STATE=ROOT/'post_load_queue.json'
def save(v):
 tmp=STATE.with_name(STATE.name+'.tmp');fd=os.open(tmp,os.O_CREAT|os.O_TRUNC|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(v,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(tmp,STATE)
def main():
 if Path(sys.executable).resolve()!=PY.resolve() or len(sys.argv)!=3:raise ValueError('expected verified interpreter and load guard identity')
 pid,birth=map(int,sys.argv[1:]);s={'scope':'synthetic_offline_followup_only','queue_pid':os.getpid(),'load_guard_pid':pid,'load_guard_birth':birth};env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1')
 while True:
  identity=guard4b.identity(pid)
  if not identity or identity['ticks']!=birth or identity['state'] in ('Z','X'):break
  s['status']='waiting_for_existing_synthetic_load';save(s);time.sleep(15)
 if not (ROOT/'receipts/PARTIAL_ADDITIVE_LOAD.json').is_file():s['status']='load_failed_or_stopped_without_receipt';save(s);raise RuntimeError('synthetic load did not produce its receipt')
 for task in ('audit_cohort_load','test_suite_receipt'):
  s['status']='running_'+task;save(s);rc=subprocess.run([str(PY),'-I','-B',str(HERE/'guarded_more.py'),task],cwd=ROOT,env=env,stdin=subprocess.DEVNULL).returncode
  if rc:s.update(status='offline_followup_failed',task=task,returncode=rc);save(s);raise RuntimeError(task+' failed: '+str(rc))
 s['status']='measuring_post_test_disk_metadata_only';save(s)
 if not (ROOT/'receipts/QUIET_DISK_BASELINE.json').exists():
  rc=subprocess.run([str(PY),'-I','-B',str(HERE/'quiet_disk_baseline.py')],cwd=ROOT,env=env,stdin=subprocess.DEVNULL).returncode
  if rc:s.update(status='offline_followup_failed',task='quiet_disk_baseline',returncode=rc);save(s);raise RuntimeError('quiet disk baseline failed: '+str(rc))
 s.update(status='offline_followup_complete_live_still_blocked');save(s);print(json.dumps(s),flush=True)
if __name__=='__main__':main()
