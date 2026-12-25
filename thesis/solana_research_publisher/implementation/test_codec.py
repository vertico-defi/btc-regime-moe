import unittest
from codec import ARMS,encode,decode,digest,SIZE

def sample():
 return dict(experiment_id='gate-moe-forward',source_timestamp_ms=1000,snapshot_timestamp_ms=1001,last_inference_ms=999,portfolios=[dict(model_id=f'{a}.{seed}',seed=seed,position=-1,status='available',equity=101.123456,initial_equity=100.,realized_pnl=2.,unrealized_pnl=None,cumulative_return=.01123456,max_drawdown=.1,trades=5,turnover=11,last_inference_ms=999) for a in ARMS for seed in (42,43,44)])
class CodecTest(unittest.TestCase):
 def test_roundtrip(self):
  b=encode(sample()); self.assertEqual(len(b),SIZE); p=decode(b)['portfolios']; self.assertEqual(len(p),18); self.assertEqual(p[0]['equity'],101.123456); self.assertIsNone(p[0]['unrealized_pnl']); self.assertEqual(len(digest(b)),32)
 def test_duplicate_account(self):
  s=sample();s['portfolios'][-1]=s['portfolios'][0]
  with self.assertRaises(ValueError): encode(s)
 def test_bad_layout(self):
  b=bytearray(encode(sample()));b[32]=9
  with self.assertRaises(ValueError): decode(b)
if __name__=='__main__':unittest.main()
