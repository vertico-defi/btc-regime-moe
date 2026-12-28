"""Cross-check actual offline Rust fixture states with the Python observer."""
import hashlib,json,os,re,sys,time,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;P=ROOT/'publisher_v2_program_candidate'
sys.path.insert(0,str(HERE));sys.path.append(str(EX/'gate_moe_forward_expanded/src'))
import publisher_v2_client_candidate as client
from clock_guard import ClockProbe

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main(run):
 py=EX/'macrohft_benchmark/.venv311/bin/python'
 if Path(sys.executable).resolve()!=py.resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
 os.umask(0o077);run=Path(run).absolute()
 if run.parent!=P or run.resolve()!=run or run.is_symlink() or not re.fullmatch(r'commit_observation_build_[0-9a-f]{32}',run.name):raise ValueError('unsafe fixture build path')
 probe=ClockProbe(ROOT,EX)
 for _ in range(3):
  sample=probe.read()
  if sample['alerts'] or sample['warnings']:raise ValueError('resource guard is not healthy')
  time.sleep(2)
 manifest=json.loads((run/'manifest.json').read_text());guard=run/'guard.jsonl';log=run/'cargo.log';rows=[json.loads(line) for line in guard.read_text().splitlines()]
 if manifest.get('status')!='pass_guarded_offline_rust_fixture_only' or manifest.get('guard_log_sha256')!=sha(guard) or manifest.get('cargo_log_sha256')!=sha(log) or not rows or rows[-1].get('state')!='exited' or rows[-1].get('returncode')!=0:raise ValueError('guarded Rust fixture evidence differs')
 for name,digest in manifest['source_sha256'].items():
  path=P/name
  if path.resolve()!=path or not path.is_file() or sha(path)!=digest:raise ValueError('Rust fixture source differs')
 prior=P/'COMMIT_OBSERVATION_VERIFICATION_1798465937690986185.json';doc=json.loads(prior.read_text())
 if doc.get('status')!='pass_synthetic_commit_observation_and_recovery_only' or doc.get('tests_passed')!=10:raise ValueError('Python fixture evidence missing')
 for name,digest in doc['source_sha256'].items():
  if name.startswith('rust/'):continue
  if sha(HERE/name)!=digest:raise ValueError('Python fixture source differs')
 text=log.read_text()
 if 'test emit_rejected_recovered_and_committed_fixture_states ... ok' not in text or 'test result: ok. 1 passed; 0 failed' not in text:raise ValueError('Rust fixture did not pass')
 states={}
 for name in ('BASELINE','REJECTED','CLEARED','COMMITTED','EXPECTED'):
  matches=re.findall(r'OBS_'+name+r'=([0-9a-f]+)',text)
  if len(matches)!=1:raise ValueError('missing or duplicate Rust fixture state '+name)
  states[name]=bytes.fromhex(matches[0])
 authority=b'a'*32;before=states['BASELINE'];rejected=states['REJECTED'];cleared=states['CLEARED'];committed=states['COMMITTED'];payload=states['EXPECTED']
 rejection=client.observe_commit(before,rejected,authority,payload,2)
 if rejection.get('status')!='rejected_stage_recovery_required' or rejection.get('rejection_code')!=1 or rejection.get('prior_commit_preserved') is not True:raise ValueError('Rust rejection was not recognized')
 staged=client.parse(rejected,authority)['staged_data'];folder=ROOT/'tmp/synthetic'/('rust_commit_observe_'+uuid.uuid4().hex);folder.mkdir(mode=0o700,parents=True);archive=folder/'stage.bin';fd=os.open(archive,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as stream:stream.write(staged);stream.flush();os.fsync(stream.fileno())
 abort=client.observe_abort(rejected,cleared,authority,2,authorized=True,archive_path=archive);success=client.observe_commit(cleared,committed,authority,payload,2)
 if abort.get('status')!='rejected_stage_cleared_prior_commit_preserved_only' or success.get('status')!='committed_observed_only':raise ValueError('Rust recovery or commit observation failed')
 sample=probe.read()
 if sample['alerts'] or sample['warnings']:raise ValueError('resource guard changed during verification')
 result={'status':'pass_synthetic_rust_python_state_interoperability_only','rust_manifest_sha256':sha(run/'manifest.json'),'rust_log_sha256':sha(log),'python_verification_sha256':sha(prior),'client_sha256':sha(HERE/'publisher_v2_client_candidate.py'),'verifier_sha256':sha(HERE/'verify_v2_rust_observation.py'),'rejection_code':rejection['rejection_code'],'prior_commit_preserved':rejection['prior_commit_preserved'],'archived_stage_sha256':abort['archived_stage_sha256'],'observed_commit_sha256':success['payload_sha256'],'limitations':['Offline synthetic account states only; no chain, wallet, RPC, transaction or live publisher was accessed.','Observed state does not establish transaction attribution or chain finality.','The synthetic fixture process was not a deployed program.']}
 dest=P/('RUST_COMMIT_OBSERVATION_VERIFICATION_'+str(time.time_ns())+'.json');fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as stream:json.dump(result,stream,sort_keys=True,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
 print(json.dumps({'status':result['status'],'receipt':str(dest),'receipt_sha256':sha(dest)}),flush=True)
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('supply the guarded fixture build directory')
 main(sys.argv[1])
