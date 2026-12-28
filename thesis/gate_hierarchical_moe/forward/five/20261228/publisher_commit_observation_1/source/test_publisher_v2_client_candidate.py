"""Synthetic offline account parsing and unsigned instruction preparation."""
import copy,hashlib,json,os,struct,subprocess,sys,unittest,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import publisher_v2_client_candidate as client
import test_publisher_staging_fixture as fixture_module
class Tests(unittest.TestCase):
 def setUp(self):
  fixture=fixture_module.Tests();fixture.setUp();self.old=fixture.blob;new=copy.deepcopy(fixture.snapshot);new['source_timestamp_ms']=100100;new['snapshot_timestamp_ms']=100110;self.new=client.codec.encode_fixture(new);self.authority=b'a'*32
 def raw(self,committed=True,stage=None,stage_digest=None,reason=0,partial=None,committed_payload=None,committed_seq=1):
  out=bytearray(client.ACCOUNT_SIZE);out[:8]=client.MAGIC;out[8:40]=self.authority
  if committed:
   payload=self.old if committed_payload is None else committed_payload;struct.pack_into('<Q',out,40,committed_seq);out[48:80]=hashlib.sha256(payload).digest();struct.pack_into('<I',out,124,client.SIZE);out[client.HEADER:client.HEADER+client.SIZE]=payload
  if stage is not None:
   data=stage if partial is None else stage[:partial];struct.pack_into('<Q',out,80,2);out[88:120]=stage_digest or hashlib.sha256(stage).digest();struct.pack_into('<I',out,120,len(data));out[128]=reason;out[client.HEADER+client.SIZE:client.HEADER+client.SIZE+len(data)]=data
  return bytes(out)
 def test_new_and_resumed_instructions(self):
  state=client.parse(self.raw(),self.authority);result=client.prepare(self.new,state,chunk_size=200);self.assertEqual([x[0] for x in result['instructions']],[1,2,2,3]);self.assertEqual(result['sequence'],2)
  state=client.parse(self.raw(stage=self.new,partial=100),self.authority);result=client.prepare(self.new,state,chunk_size=200);self.assertEqual([x[0] for x in result['instructions']],[2,2,3]);self.assertEqual(struct.unpack_from('<I',result['instructions'][0],9)[0],100)
 def test_rejected_stage_requires_explicit_archived_recovery(self):
  state=client.parse(self.raw(stage=self.new,stage_digest=b'x'*32,reason=1),self.authority)
  folder=client.ROOT/'tmp/synthetic'/('publisher_client_'+uuid.uuid4().hex);folder.mkdir(mode=0o700,parents=True);good=folder/'stage.bin';bad=folder/'wrong.bin'
  for path,data in ((good,self.new),(bad,self.old)):
   fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
   with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  with self.assertRaises(ValueError):client.prepare(self.new,state)
  with self.assertRaises(ValueError):client.prepare_abort(state,authorized=False,archive_path=good)
  with self.assertRaises(ValueError):client.prepare_abort(state,authorized=True,archive_path=bad)
  self.assertEqual(client.prepare_abort(state,authorized=True,archive_path=good),bytes([4])+struct.pack('<Q',2))
 def test_timestamp_rejection_and_nonmonotone_source(self):
  state=client.parse(self.raw(stage=self.old,reason=3),self.authority);self.assertEqual(state['rejection_code'],3)
  with self.assertRaises(ValueError):client.prepare(self.old,client.parse(self.raw(),self.authority))
 def test_conflicting_prefix_or_account_identity_fails(self):
  state=client.parse(self.raw(stage=self.old,stage_digest=hashlib.sha256(self.new).digest(),partial=100),self.authority)
  with self.assertRaises(ValueError):client.prepare(self.new,state)
  with self.assertRaises(ValueError):client.parse(self.raw(),b'b'*32)
  altered=bytearray(self.raw());altered[client.HEADER]^=1
  with self.assertRaises(ValueError):client.parse(bytes(altered),self.authority)
 def test_rejection_code_must_match_stage_evidence(self):
  with self.assertRaises(ValueError):client.parse(self.raw(stage=self.new,reason=1),self.authority)
  with self.assertRaises(ValueError):client.parse(self.raw(stage=self.new,reason=2),self.authority)
  with self.assertRaises(ValueError):client.parse(self.raw(stage=self.new,reason=3),self.authority)
  invalid=bytearray(self.new);invalid[0]=1;state=client.parse(self.raw(stage=bytes(invalid),reason=2),self.authority);self.assertEqual(state['rejection_code'],2)
 def test_commit_observation_never_treats_pending_or_rejected_as_success(self):
  before=self.raw();pending=self.raw(stage=self.new,partial=100);self.assertEqual(client.observe_commit(before,pending,self.authority,self.new,2)['status'],'stage_pending_not_committed')
  self.assertEqual(client.observe_commit(before,before,self.authority,self.new,2)['status'],'not_committed_observed')
  rejected=self.raw(stage=self.old,stage_digest=hashlib.sha256(self.new).digest(),reason=1)
  result=client.observe_commit(before,rejected,self.authority,self.new,2);self.assertEqual(result['status'],'rejected_stage_recovery_required');self.assertTrue(result['prior_commit_preserved'])
  committed=self.raw(committed_payload=self.new,committed_seq=2);self.assertEqual(client.observe_commit(before,committed,self.authority,self.new,2)['status'],'committed_observed_only')
  with self.assertRaisesRegex(ValueError,'requires verified recovery'):client.observe_commit(rejected,committed,self.authority,self.new,2)
  with self.assertRaises(ValueError):client.observe_commit(before,self.raw(committed_payload=self.old,committed_seq=2),self.authority,self.new,2)
 def test_archived_rejection_abort_and_subsequent_commit(self):
  before=self.raw();rejected=self.raw(stage=self.old,stage_digest=hashlib.sha256(self.new).digest(),reason=1)
  folder=client.ROOT/'tmp/synthetic'/('publisher_observe_'+uuid.uuid4().hex);folder.mkdir(mode=0o700,parents=True);archive=folder/'stage.bin';fd=os.open(archive,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
  with os.fdopen(fd,'wb') as f:f.write(self.old);f.flush();os.fsync(f.fileno())
  with self.assertRaises(ValueError):client.observe_abort(rejected,before,self.authority,2,authorized=False,archive_path=archive)
  cleared=client.observe_abort(rejected,before,self.authority,2,authorized=True,archive_path=archive);self.assertEqual(cleared['status'],'rejected_stage_cleared_prior_commit_preserved_only')
  self.assertEqual(client.prepare(self.new,client.parse(before,self.authority))['sequence'],2)
  committed=self.raw(committed_payload=self.new,committed_seq=2);self.assertEqual(client.observe_commit(before,committed,self.authority,self.new,2)['status'],'committed_observed_only')
 def test_timestamp_rejection_is_observed_without_false_commit(self):
  before=self.raw();rejected=self.raw(stage=self.old,reason=3)
  result=client.observe_commit(before,rejected,self.authority,self.old,2);self.assertEqual(result['status'],'rejected_stage_recovery_required');self.assertEqual(result['rejection_code'],3)
  with self.assertRaisesRegex(ValueError,'timestamp did not advance'):client.observe_commit(before,self.raw(committed_payload=self.old,committed_seq=2),self.authority,self.old,2)
 def test_invalid_payload_rejection_and_first_commit(self):
  invalid=bytearray(self.new);invalid[0]=1;invalid=bytes(invalid);rejected=self.raw(stage=invalid,reason=2)
  self.assertEqual(client.observe_commit(self.raw(),rejected,self.authority,invalid,2)['rejection_code'],2)
  first=client.observe_commit(self.raw(committed=False),self.raw(committed_payload=self.new,committed_seq=1),self.authority,self.new,1)
  self.assertEqual(first['status'],'committed_observed_only')
 def test_restart_reconstructs_archived_recovery_and_next_observed_commit(self):
  folder=client.ROOT/'tmp/synthetic'/('publisher_observe_restart_'+uuid.uuid4().hex);folder.mkdir(mode=0o700,parents=True)
  values={'rejected.bin':self.raw(stage=self.old,stage_digest=hashlib.sha256(self.new).digest(),reason=1),'cleared.bin':self.raw(),'committed.bin':self.raw(committed_payload=self.new,committed_seq=2),'stage.bin':self.old,'expected.bin':self.new}
  for name,data in values.items():
   fd=os.open(folder/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
   with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  code='import json,sys;from pathlib import Path;sys.path.insert(0,sys.argv[1]);import publisher_v2_client_candidate as c;p=Path(sys.argv[2]);r=c.observe_abort((p/"rejected.bin").read_bytes(),(p/"cleared.bin").read_bytes(),b"a"*32,2,authorized=True,archive_path=p/"stage.bin");s=c.observe_commit((p/"cleared.bin").read_bytes(),(p/"committed.bin").read_bytes(),b"a"*32,(p/"expected.bin").read_bytes(),2);print(json.dumps([r["status"],s["status"]]))'
  child=subprocess.run([sys.executable,'-I','-B','-c',code,str(Path(__file__).resolve().parent),str(folder)],stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=10)
  self.assertEqual(child.returncode,0,child.stderr);self.assertEqual(json.loads(child.stdout),['rejected_stage_cleared_prior_commit_preserved_only','committed_observed_only'])
if __name__=='__main__':unittest.main()
