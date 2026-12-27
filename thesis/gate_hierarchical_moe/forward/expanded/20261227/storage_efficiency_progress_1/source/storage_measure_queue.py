"""Guarded synthetic tests followed by non-authorizing allocation sampling."""
import json,os,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python';STATE=ROOT/'storage_measure_queue.json'
def save(v):
 temp=STATE.with_name(STATE.name+'.tmp');fd=os.open(temp,os.O_CREAT|os.O_TRUNC|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(v,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(temp,STATE)
def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1');state={'scope':'synthetic_tests_and_metadata_only','queue_pid':os.getpid()}
 for task in ('test_suite_receipt','owned_storage_monitor'):
  if task=='owned_storage_monitor' and (ROOT/'receipts/OWNED_STORAGE_MEASUREMENT.json').exists():raise ValueError('existing measurement requires review')
  state['status']='running_'+task;save(state);rc=subprocess.run([str(PY),'-I','-B',str(HERE/'guarded_more.py'),task],cwd=ROOT,env=env,stdin=subprocess.DEVNULL).returncode
  if rc:state.update(status='failed',task=task,returncode=rc);save(state);raise RuntimeError(task+' failed: '+str(rc))
 state['status']='metadata_complete_not_authorization';save(state);print(json.dumps(state),flush=True)
if __name__=='__main__':main()
