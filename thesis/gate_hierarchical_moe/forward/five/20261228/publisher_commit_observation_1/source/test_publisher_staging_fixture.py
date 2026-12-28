"""Purely synthetic staged-commit and v2 consumer tests."""
import copy,hashlib,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import publisher_v2_codec_fixture as codec
from publisher_staging_fixture import SyntheticState
from publisher_migration_fixture import FixtureConsumer
class Tests(unittest.TestCase):
 def setUp(self):
  self.authority=b'a'*32;self.state=SyntheticState(self.authority);self.consumer=FixtureConsumer();self.rows=[{'model_id':k,'upstream_seed':42,'position':0,'status':'available','equity':10000.,'initial_equity':10000.,'realized_pnl':0.,'unrealized_pnl':0.,'cumulative_return':0.,'max_drawdown':0.,'trades':0,'turnover':0,'last_inference_ms':100000} for k in codec.ROSTER];self.snapshot={'synthetic_fixture':True,'schema_version':2,'portfolio_count':5,'source_timestamp_ms':100000,'snapshot_timestamp_ms':100100,'last_inference_ms':100000,'portfolios':self.rows};self.blob=codec.encode_fixture(self.snapshot)
 def test_staged_resume_and_consumer(self):
  self.state.begin(self.authority,1,hashlib.sha256(self.blob).digest());self.state.append(self.authority,1,0,self.blob[:100])
  with self.assertRaises(ValueError):self.state.abort_failed(self.authority,1)
  with self.assertRaises(ValueError):self.state.commit(self.authority,1)
  self.state.append(self.authority,1,100,self.blob[100:]);out=self.state.commit(self.authority,1);self.assertEqual(out['portfolio_count'],5);self.assertEqual(self.consumer.ingest(self.state.committed,synthetic_fixture=True)['count'],5)
 def test_rejects_bad_authority_order_digest_and_replay(self):
  with self.assertRaises(ValueError):self.state.begin(b'b'*32,1,hashlib.sha256(self.blob).digest())
  self.state.begin(self.authority,1,b'x'*32)
  with self.assertRaises(ValueError):self.state.append(self.authority,1,1,self.blob[:10])
  self.state.append(self.authority,1,0,self.blob)
  with self.assertRaisesRegex(ValueError,'digest'):self.state.commit(self.authority,1)
  self.assertIsNone(self.state.committed)
 def test_rejects_nonmonotone_source_without_replacing_prior(self):
  self.state.begin(self.authority,1,hashlib.sha256(self.blob).digest());self.state.append(self.authority,1,0,self.blob);self.state.commit(self.authority,1)
  changed=copy.deepcopy(self.snapshot);changed['snapshot_timestamp_ms']+=1;blob=codec.encode_fixture(changed);self.state.begin(self.authority,2,hashlib.sha256(blob).digest());self.state.append(self.authority,2,0,blob)
  with self.assertRaisesRegex(ValueError,'nonmonotone'):self.state.commit(self.authority,2)
  self.assertEqual(self.state.committed,self.blob);self.assertEqual(self.state.sequence,1)
if __name__=='__main__':unittest.main()
