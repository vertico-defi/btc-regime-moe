"""Offline-only compact audit, tests and sanitized source-publication retry."""
import json,os,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));import guard4b as g
PY=EX/'macrohft_benchmark/.venv311/bin/python';STATE=ROOT/'post_fast_queue.json'
def save(v):
 p=STATE.with_name(STATE.name+'.tmp');fd=os.open(p,os.O_CREAT|os.O_TRUNC|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(v,f,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(p,STATE)
def alive(pid,birth):
 v=g.identity(pid);return bool(v and v['ticks']==birth and v['state'] not in ('Z','X'))
def main():
 if Path(sys.executable).resolve()!=PY.resolve() or len(sys.argv)!=5:raise ValueError('expected verified interpreter and process identities')
 load,birth,sampler,sampler_birth=map(int,sys.argv[1:]);s={'scope':'synthetic_offline_followup_only','queue_pid':os.getpid(),'load_guard_pid':load,'load_guard_birth':birth};env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1')
 while alive(load,birth):s['status']='waiting_for_synthetic_compact_load';save(s);time.sleep(15)
 if not (ROOT/'receipts/SYNTHETIC_COMPACT_FAST_LOAD.json').is_file():s['status']='compact_load_failed_or_incomplete';save(s);raise RuntimeError('compact synthetic load has no passing receipt')
 s['status']='running_independent_compact_audit';save(s);wrapper=HERE/('guarded_metadata_audit.py' if alive(sampler,sampler_birth) else 'guarded_more.py');rc=subprocess.run([str(PY),'-I','-B',str(wrapper),'audit_compact_fast_load'],cwd=ROOT,env=env,stdin=subprocess.DEVNULL).returncode
 if rc and wrapper.name=='guarded_metadata_audit.py' and not alive(sampler,sampler_birth):rc=subprocess.run([str(PY),'-I','-B',str(HERE/'guarded_more.py'),'audit_compact_fast_load'],cwd=ROOT,env=env,stdin=subprocess.DEVNULL).returncode
 if rc:s.update(status='independent_audit_failed',returncode=rc);save(s);raise RuntimeError('independent compact audit failed')
 while alive(sampler,sampler_birth):s['status']='waiting_for_metadata_sampler_before_full_tests';save(s);time.sleep(30)
 s['status']='running_synthetic_wal_comparison';save(s);wal_rc=subprocess.run([str(PY),'-I','-B',str(HERE/'guarded_more.py'),'wal_benchmark'],cwd=ROOT,env=env,stdin=subprocess.DEVNULL).returncode;s['wal_benchmark_returncode']=wal_rc;save(s)
 s['status']='running_source_bound_tests';save(s);rc=subprocess.run([str(PY),'-I','-B',str(HERE/'guarded_more.py'),'test_suite_receipt'],cwd=ROOT,env=env,stdin=subprocess.DEVNULL).returncode
 if rc:s.update(status='source_bound_tests_failed',returncode=rc);save(s);raise RuntimeError('source-bound tests failed')
 s['status']='publishing_sanitized_source_only';save(s);rc=subprocess.run([str(PY),'-I','-B',str(HERE/'publish_storage_progress_3.py')],cwd=ROOT,env=env,stdin=subprocess.DEVNULL).returncode
 s.update(status='synthetic_verification_complete_live_still_blocked' if wal_rc==0 else 'wal_comparison_failed_live_still_blocked',publication='verified' if rc==0 else 'pending',publication_returncode=rc);save(s);print(json.dumps(s),flush=True)
if __name__=='__main__':main()
