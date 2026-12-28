"""Run and bind duration-only synthetic tests; does not launch a pilot."""
import json,os,subprocess,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import duration_amendment as a
if Path(sys.executable).resolve()!=a.original.PY.resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
before={n:a.sha(a.HERE/n) for n in a.SOURCES}
p=subprocess.run([sys.executable,'-I','-B',str(a.HERE/'test_duration_amendment.py')],cwd=a.ROOT,capture_output=True,text=True,timeout=120)
if p.returncode:raise RuntimeError('synthetic tests failed: '+p.stderr[-4000:])
if before!={n:a.sha(a.HERE/n) for n in a.SOURCES}:raise ValueError('source changed during tests')
out={'status':'pass_duration_amendment_synthetic_tests_only','source_sha256':before,'test_output':p.stderr,'utc_ns':time.time_ns(),'limitations':['Synthetic checks do not replace the real-data pilot, independently reconstructed predictions, resource guard or recovery verification.']}
dest=a.ROOT/'DURATION_AMENDMENT_TESTS_V1.json';fd=os.open(dest,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'w') as f:json.dump(out,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'status':out['status'],'receipt':str(dest),'source_count':len(before)}))
