"""Verify synthetic Rust/Python commit and archived-stage abort interoperability."""
import hashlib,json,os,re,sys,time,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;P=ROOT/'publisher_v2_program_candidate';sys.path.insert(0,str(HERE))
import publisher_v2_client_candidate as client
import test_publisher_v2_client_candidate as fixtures
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 prior=P/'CLIENT_VERIFICATION_1798458793101156904.json';old=json.loads(prior.read_text());log=P/'retest3_cargo_test.log';text=log.read_text();guard=P/'retest3_build_guard.jsonl';rows=[json.loads(line) for line in guard.read_text().splitlines()]
 if old.get('status')!='pass_synthetic_client_program_interoperability_only' or old.get('compiled_registry_crates_verified',0)<1 or not rows or rows[-1].get('state')!='exited' or rows[-1].get('returncode')!=0:raise ValueError('prior or current candidate test incomplete')
 if old['retest_log_sha256']!=sha(P/'retest2_cargo_test.log') or old['retest_guard_sha256']!=sha(P/'retest2_build_guard.jsonl'):raise ValueError('prior retest evidence changed')
 for name in ('validator_rejects_malformed_and_legacy','rejected_stages_preserve_commit_and_recover_with_authority','print_synthetic_wire_for_independent_codec_check','python_client_instructions_commit_synthetic_payload'):
  if not re.search(r'^test tests::'+name+r' \.\.\. ok$',text,re.M):raise ValueError('candidate test missing: '+name)
 if 'test result: ok. 4 passed; 0 failed' not in text:raise ValueError('unexpected candidate test summary')
 lines=(P/'tests/client_fixture.hex').read_text().splitlines();payload=bytes.fromhex(lines[0].removeprefix('payload='));instructions=[bytes.fromhex(x.removeprefix('op=')) for x in lines[1:-1]];abort=bytes.fromhex(lines[-1].removeprefix('abort='))
 raw=bytearray(client.ACCOUNT_SIZE);raw[:8]=client.MAGIC;raw[8:40]=b'a'*32;state=client.parse(bytes(raw),b'a'*32)
 if client.prepare(payload,state)['instructions']!=instructions or len(instructions)!=4:raise ValueError('synthetic Python commit instructions differ')
 t=fixtures.Tests();t.setUp();rejected=client.parse(t.raw(stage=t.new,stage_digest=b'x'*32,reason=1),t.authority);folder=ROOT/'tmp/synthetic'/('publisher_abort_verify_'+uuid.uuid4().hex);folder.mkdir(mode=0o700,parents=True);path=folder/'stage.bin';fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(t.new);f.flush();os.fsync(f.fileno())
 if client.prepare_abort(rejected,authorized=True,archive_path=path)!=abort:raise ValueError('synthetic Python abort differs')
 if old['source_sha256']['Cargo.toml']!=sha(P/'Cargo.toml') or old['source_sha256']['Cargo.lock']!=sha(P/'Cargo.lock'):raise ValueError('dependency specification changed')
 sources={str(x.relative_to(P)):sha(x) for x in (P/'Cargo.toml',P/'Cargo.lock',P/'src/lib.rs',P/'tests/client_fixture.hex')};sources.update({'client/'+n:sha(HERE/n) for n in ('publisher_v2_client_candidate.py','publisher_v2_codec_fixture.py','test_publisher_v2_client_candidate.py')})
 out={'status':'pass_synthetic_client_commit_and_abort_only','source_sha256':sources,'prior_receipt_sha256':sha(prior),'compiled_registry_crates_verified':old['compiled_registry_crates_verified'],'retest_log_sha256':sha(log),'retest_guard_sha256':sha(guard),'synthetic_payload_sha256':hashlib.sha256(payload).hexdigest(),'synthetic_instruction_count':len(instructions),'synthetic_abort_bytes':len(abort),'rust_tests_passed':4,'utc_ns':time.time_ns(),'limitations':['The candidate source changed to add the client abort test after the previous retest.','No independent continuous source watcher was present during compilation.','Archive proof and authorization are synthetic; no chain, wallet, RPC, transaction or live publisher was tested.']}
 dest=P/('RECOVERY_CLIENT_VERIFICATION_'+str(time.time_ns())+'.json');fd=os.open(dest,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(out,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':out['status'],'compiled_registry_crates_verified':out['compiled_registry_crates_verified'],'synthetic_instruction_count':len(instructions),'synthetic_abort_bytes':len(abort),'receipt':str(dest),'receipt_sha256':sha(dest)}))
if __name__=='__main__':main()
