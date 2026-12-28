"""Synthetic consumer migration checks; never touches a live source."""
import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import publisher_v2_codec_fixture as c
from publisher_migration_fixture import FixtureConsumer
class Tests(unittest.TestCase):
 def setUp(self):
  self.rows=[{'model_id':k,'upstream_seed':42,'position':0,'status':'available','equity':10000.,'initial_equity':10000.,'realized_pnl':0.,'unrealized_pnl':0.,'cumulative_return':0.,'max_drawdown':0.,'trades':0,'turnover':0,'last_inference_ms':100000} for k in c.ROSTER];self.s={'synthetic_fixture':True,'schema_version':2,'portfolio_count':5,'source_timestamp_ms':100000,'snapshot_timestamp_ms':100100,'last_inference_ms':100000,'portfolios':self.rows};self.consumer=FixtureConsumer()
 def test_separate_histories_and_idempotence(self):
  oldrows=[dict(self.rows[0],model_id=f'{a}.{s}',seed=s) for a in c.legacy.ARMS for s in (42,43,44)];old={'experiment_id':'gate-moe-forward','source_timestamp_ms':90000,'snapshot_timestamp_ms':100100,'last_inference_ms':90000,'portfolios':oldrows}
  a=c.legacy.encode(old);b=c.encode_fixture(self.s);self.assertEqual(self.consumer.ingest(a,synthetic_fixture=True)['count'],18);self.assertEqual(self.consumer.ingest(b,synthetic_fixture=True)['count'],5);self.assertEqual(self.consumer.ingest(b,synthetic_fixture=True)['status'],'synthetic_duplicate_ignored');self.assertEqual(len(self.consumer.histories['legacy']),1);self.assertEqual(len(self.consumer.histories['successor']),1)
 def test_conflict_and_nonfixture_fail(self):
  b=c.encode_fixture(self.s);self.consumer.ingest(b,synthetic_fixture=True);changed=copy.deepcopy(self.s);changed['portfolios'][0]['equity']=9999.
  with self.assertRaises(ValueError):self.consumer.ingest(c.encode_fixture(changed),synthetic_fixture=True)
  with self.assertRaises(ValueError):self.consumer.ingest(b)
if __name__=='__main__':unittest.main()
