"""Run offline tests in-process and bind the result to exact source bytes."""
import hashlib,io,json,os,sys,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def hashes():return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted([*(ROOT/'src').glob('*.py'),*(ROOT/'tests').glob('*.py')])}
def main():
 before=hashes();stream=io.StringIO();suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'));started=time.monotonic();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);after=hashes()
 if before!=after:raise ValueError('source changed while tests were running')
 if not result.wasSuccessful() or result.testsRun==0:print(stream.getvalue(),file=sys.stderr);raise SystemExit(1)
 run_id=str(time.time_ns());log=(stream.getvalue()).encode();path=ROOT/'receipts'/('OFFLINE_TESTS_'+run_id+'.log');fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'wb') as f:f.write(log);f.flush();os.fsync(f.fileno())
 receipt={'status':'pass_offline_tests_only','tests':result.testsRun,'elapsed_seconds':round(time.monotonic()-started,3),'source_sha256':before,'log_name':path.name,'log_sha256':hashlib.sha256(log).hexdigest(),'limitations':['Offline synthetic tests do not certify historical parity, public connectivity, live load or production operation.']};out=ROOT/'receipts'/('OFFLINE_TESTS_'+run_id+'.json');fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(receipt,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':receipt['status'],'tests':receipt['tests'],'elapsed_seconds':receipt['elapsed_seconds']}),flush=True)
if __name__=='__main__':main()
