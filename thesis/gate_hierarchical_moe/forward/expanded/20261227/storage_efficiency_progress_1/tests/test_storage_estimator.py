import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from storage_estimator import preview
class StorageEstimatorTest(unittest.TestCase):
 def sample(self):return [{'seconds':i*30,'free_bytes':1000000000-i*1000,'durable_bytes':i*600,'temporary_bytes':i*400} for i in range(61)]
 def test_owner_growth_is_not_attributed_as_unexplained(self):
  r=preview(self.sample(),100,200,0,0);self.assertEqual(r['unexplained_net_depletion_bytes_per_day'],0);self.assertGreater(r['own_sustained_bytes_per_day'],0);self.assertGreaterEqual(r['required_bytes_for_24h'],r['reserve_bytes']+r['drain_and_temporary_buffer_bytes'])
 def test_burst_is_budgeted_once_and_retained_separately(self):
  rows=self.sample()
  for i in range(20,30):rows[i]['free_bytes']-=100000
  r=preview(rows,100,200,0,0);self.assertGreaterEqual(r['unexplained_five_minute_burst_bytes'],100000);self.assertEqual(r['status'],'non_authorizing_storage_preview_only')
 def test_missing_or_sparse_samples_fail_closed(self):
  with self.assertRaises(ValueError):preview(self.sample()[:5],100,200,0,0)
  r=self.sample();r[5]['seconds']+=100
  with self.assertRaises(ValueError):preview(r,100,200,0,0)
