"""Verify offline commit-observation and archived-recovery logic in fixtures."""
import hashlib,json,os,re,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;P=ROOT/'publisher_v2_program_candidate'
sys.path.insert(0,str(HERE));sys.path.append(str(EX/'gate_moe_forward_expanded/src'))
from clock_guard import ClockProbe

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 py=EX/'macrohft_benchmark/.venv311/bin/python'
 if Path(sys.executable).resolve()!=py.resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
 os.umask(0o077);probe=ClockProbe(ROOT,EX)
 for _ in range(3):
  sample=probe.read()
  if sample['alerts'] or sample['warnings']:raise ValueError('resource guard is not healthy')
  time.sleep(2)
 prior=P/'RECOVERY_CLIENT_VERIFICATION_1798458933400278720.json';doc=json.loads(prior.read_text());log=P/'retest3_cargo_test.log';guard=P/'retest3_build_guard.jsonl';rows=[json.loads(line) for line in guard.read_text().splitlines()]
 if doc.get('status')!='pass_synthetic_client_commit_and_abort_only' or doc['source_sha256']['src/lib.rs']!=sha(P/'src/lib.rs') or doc['retest_log_sha256']!=sha(log) or doc['retest_guard_sha256']!=sha(guard) or not rows or rows[-1].get('state')!='exited' or rows[-1].get('returncode')!=0:raise ValueError('prior Rust fixture evidence differs')
 local=('publisher_v2_client_candidate.py','publisher_v2_codec_fixture.py','test_publisher_v2_client_candidate.py','test_publisher_staging_fixture.py','publisher_staging_fixture.py','publisher_migration_fixture.py','verify_v2_commit_observation.py');paths={n:HERE/n for n in local};paths.update({'rust/Cargo.toml':P/'Cargo.toml','rust/Cargo.lock':P/'Cargo.lock','rust/lib.rs':P/'src/lib.rs','rust/client_fixture.hex':P/'tests/client_fixture.hex'})
 before={n:sha(path) for n,path in paths.items()};code='import sys,unittest;sys.path.insert(0,sys.argv[1]);r=unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromName("test_publisher_v2_client_candidate"));sys.exit(not r.wasSuccessful())'
 env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1');p=subprocess.run([str(py),'-I','-B','-c',code,str(HERE)],cwd=ROOT,env=env,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=45)
 if p.returncode or not re.search(r'Ran 10 tests? in ',p.stderr) or not p.stderr.rstrip().endswith('OK'):raise RuntimeError('offline client tests failed: '+p.stderr[-3000:])
 sample=probe.read()
 if sample['alerts'] or sample['warnings'] or before!={n:sha(path) for n,path in paths.items()}:raise ValueError('guard or source changed during verification')
 result={'status':'pass_synthetic_commit_observation_and_recovery_only','source_sha256':before,'tests_passed':10,'test_output':p.stderr,'prior_rust_receipt_sha256':sha(prior),'prior_rust_log_sha256':sha(log),'prior_rust_guard_sha256':sha(guard),'limitations':['Synthetic account bytes and archived stages only; no chain, wallet, RPC, transaction or live publisher was accessed.','Observed state does not establish transaction attribution or chain finality.','Prior Rust test evidence is reused; no Rust rebuild was performed.']}
 dest=P/('COMMIT_OBSERVATION_VERIFICATION_'+str(time.time_ns())+'.json');fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as stream:json.dump(result,stream,sort_keys=True,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
 print(json.dumps({'status':result['status'],'tests_passed':result['tests_passed'],'receipt':str(dest),'receipt_sha256':sha(dest)}),flush=True)
if __name__=='__main__':main()
