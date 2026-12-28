"""Synthetic offline account parsing and unsigned instruction preparation."""
import copy,hashlib,os,struct,sys,unittest,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import publisher_v2_client_candidate as client
import test_publisher_staging_fixture as fixture_module
class Tests(unittest.TestCase):
 def setUp(self):
  fixture=fixture_module.Tests();fixture.setUp();self.old=fixture.blob;new=copy.deepcopy(fixture.snapshot);new['source_timestamp_ms']=100100;new['snapshot_timestamp_ms']=100110;self.new=client.codec.encode_fixture(new);self.authority=b'a'*32
 def raw(self,committed=True,stage=None,stage_digest=None,reason=0,partial=None):
  out=bytearray(client.ACCOUNT_SIZE);out[:8]=client.MAGIC;out[8:40]=self.authority
  if committed:struct.pack_into('<Q',out,40,1);out[48:80]=hashlib.sha256(self.old).digest();struct.pack_into('<I',out,124,client.SIZE);out[client.HEADER:client.HEADER+client.SIZE]=self.old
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
if __name__=='__main__':unittest.main()
