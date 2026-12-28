"""Independently verify isolated candidate build logs and crate checksums."""
import hashlib,json,os,re,time,tomllib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'publisher_v2_program_candidate'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 lock=tomllib.loads((P/'Cargo.lock').read_text());packages={(x['name'],x['version']):x['checksum'] for x in lock['package'] if x.get('source','').startswith('registry+')};log=(P/'locked_cargo_test.log').read_text();guard=[json.loads(line) for line in (P/'locked_build_guard.jsonl').read_text().splitlines()]
 if not guard or guard[-1].get('state')!='exited' or guard[-1].get('returncode')!=0:raise ValueError('candidate build did not exit successfully')
 for name in ('validator_rejects_malformed_and_legacy','rejected_stages_preserve_commit_and_recover_with_authority'):
  if not re.search(r'^test tests::'+name+r' \.\.\. ok$',log,re.M):raise ValueError('candidate test missing: '+name)
 if 'test result: ok. 2 passed; 0 failed' not in log:raise ValueError('unexpected candidate test summary')
 compiled=set(re.findall(r'^\s*Compiling ([A-Za-z0-9_-]+) v([^\s]+)',log,re.M));compiled.discard(('research_snapshot','0.1.0'));verified={}
 for key in sorted(compiled):
  expected=packages.get(key)
  if expected is None:raise ValueError('compiled crate absent from lockfile: '+str(key))
  files=list((P/'cargo_home/registry/cache').glob('*/'+key[0]+'-'+key[1]+'.crate'))
  if len(files)!=1 or sha(files[0])!=expected:raise ValueError('crate archive checksum mismatch: '+str(key))
  verified[key[0]+'@'+key[1]]=expected
 if not verified:raise ValueError('no compiled registry crates found')
 sources={str(x.relative_to(P)):sha(x) for x in (P/'Cargo.toml',P/'Cargo.lock',P/'src/lib.rs')}
 out={'status':'pass_local_candidate_build_only','source_sha256':sources,'cargo_log_sha256':sha(P/'locked_cargo_test.log'),'guard_log_sha256':sha(P/'locked_build_guard.jsonl'),'compiled_registry_crates_verified':len(verified),'crate_checksums':verified,'tests_passed':2,'utc_ns':time.time_ns(),'limitations':['No continuous independent source watcher was present during compilation.','Does not verify on-chain execution, deployment, wallet control, live publisher integration or transactions.']}
 dest=P/('BUILD_VERIFICATION_'+str(time.time_ns())+'.json');fd=os.open(dest,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(out,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':out['status'],'compiled_registry_crates_verified':len(verified),'receipt':str(dest),'receipt_sha256':sha(dest)}))
if __name__=='__main__':main()
