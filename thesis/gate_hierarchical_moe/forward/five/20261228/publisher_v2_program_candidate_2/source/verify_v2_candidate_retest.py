"""Verify offline Rust retest, pinned crate evidence and Python wire parity."""
import hashlib,json,os,re,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;P=ROOT/'publisher_v2_program_candidate';sys.path.insert(0,str(HERE))
import publisher_v2_codec_fixture as codec
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 first=P/'BUILD_VERIFICATION_1798458486035156130.json';prior=json.loads(first.read_text());log=P/'retest_cargo_test.log';text=log.read_text();guard=P/'retest_build_guard.jsonl';rows=[json.loads(line) for line in guard.read_text().splitlines()]
 if prior.get('status')!='pass_local_candidate_build_only' or prior.get('compiled_registry_crates_verified',0)<1 or not rows or rows[-1].get('state')!='exited' or rows[-1].get('returncode')!=0:raise ValueError('candidate build or retest incomplete')
 if prior['cargo_log_sha256']!=sha(P/'locked_cargo_test.log') or prior['guard_log_sha256']!=sha(P/'locked_build_guard.jsonl'):raise ValueError('initial build evidence changed')
 for name in ('validator_rejects_malformed_and_legacy','rejected_stages_preserve_commit_and_recover_with_authority','print_synthetic_wire_for_independent_codec_check'):
  if not re.search(r'^test tests::'+name+r' \.\.\. ok$',text,re.M):raise ValueError('retest case missing: '+name)
 if 'test result: ok. 3 passed; 0 failed' not in text:raise ValueError('unexpected retest summary')
 matches=re.findall(r'V2_SYNTHETIC_WIRE=([0-9a-f]+)',text)
 if len(matches)!=1:raise ValueError('synthetic Rust wire missing or duplicated')
 raw=bytes.fromhex(matches[0]);decoded=codec.decode_fixture(raw);decoded['synthetic_fixture']=True;decoded['portfolio_count']=5
 if codec.encode_fixture(decoded)!=raw or [r['model_id'] for r in decoded['portfolios']]!=list(codec.ROSTER):raise ValueError('Rust/Python synthetic wire mismatch')
 sources={str(x.relative_to(P)):sha(x) for x in (P/'Cargo.toml',P/'Cargo.lock',P/'src/lib.rs')}
 if prior['source_sha256']['Cargo.toml']!=sources['Cargo.toml'] or prior['source_sha256']['Cargo.lock']!=sources['Cargo.lock']:raise ValueError('dependency specification changed')
 out={'status':'pass_local_candidate_retest_and_synthetic_wire_only','source_sha256':sources,'initial_build_receipt_sha256':sha(first),'compiled_registry_crates_verified':prior['compiled_registry_crates_verified'],'retest_log_sha256':sha(log),'retest_guard_sha256':sha(guard),'synthetic_wire_sha256':hashlib.sha256(raw).hexdigest(),'synthetic_wire_bytes':len(raw),'tests_passed':3,'utc_ns':time.time_ns(),'limitations':['The candidate source changed to add the synthetic wire test after the first build; retest is bound to the current source.','No independent continuous source watcher was present during compilation.','No on-chain deployment, wallet, RPC, transaction or live publisher integration was tested.']}
 dest=P/('RETEST_VERIFICATION_'+str(time.time_ns())+'.json');fd=os.open(dest,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(out,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':out['status'],'compiled_registry_crates_verified':out['compiled_registry_crates_verified'],'synthetic_wire_bytes':len(raw),'receipt':str(dest),'receipt_sha256':sha(dest)}))
if __name__=='__main__':main()
