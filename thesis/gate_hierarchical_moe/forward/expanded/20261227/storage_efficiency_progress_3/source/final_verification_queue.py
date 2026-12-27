"""Offline-only guarded tests followed by a fresh metadata-only disk baseline."""
import json,os,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python';STATE=ROOT/'verification_queue.json'
def save(v):
 tmp=STATE.with_name(STATE.name+'.tmp');fd=os.open(tmp,os.O_CREAT|os.O_TRUNC|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(v,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(tmp,STATE)
def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1');state={'scope':'synthetic_offline_followup_only','queue_pid':os.getpid()}
 for task,path in (('guarded_tests',HERE/'guarded_more.py'),('quiet_disk_baseline',HERE/'quiet_disk_baseline.py')):
  if task=='quiet_disk_baseline' and (ROOT/'receipts/QUIET_DISK_BASELINE.json').exists():raise ValueError('existing disk receipt requires review')
  state['status']='running_'+task;save(state);args=[str(PY),'-I','-B',str(path)]+(['test_suite_receipt'] if task=='guarded_tests' else []);rc=subprocess.run(args,cwd=ROOT,env=env,stdin=subprocess.DEVNULL).returncode
  if rc:state.update(status='offline_followup_failed',task=task,returncode=rc);save(state);raise RuntimeError(task+' failed: '+str(rc))
 state['status']='offline_followup_complete_live_still_blocked';save(state);print(json.dumps(state),flush=True)
if __name__=='__main__':main()
