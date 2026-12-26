import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import registry5b as r,streams5b as s
class Registry(unittest.TestCase):
 def test_counts_and_alias(self):
  self.assertEqual(len(r.KEYS),126);self.assertEqual(sum(k.inherited for k in r.KEYS),18);self.assertEqual(len({(k.fold,k.seed,k.policy) for k in r.KEYS}),126)
  with self.assertRaises(ValueError):r.Key(1,42,'S')
 def test_neutral_stream_and_bound(self):
  t=np.array([1640995200000,1640995260000],dtype=np.int64);S=np.zeros((2,6));h=[{'expert':i+1,'scale':1.,'gain':0.} for i in range(6)];a={'single_expert':1,'allocators':{'K4':{'weights':[.25]*4},'K6':{'weights':[1/6]*6}}};v=s.forecast(t,S,h,a);self.assertEqual(v['policies'].shape,(2,12));self.assertTrue(np.all(v['policies']==.5));self.assertTrue(np.all(v['selected']==.5))
  with self.assertRaises(ValueError):s.forecast(np.array([1767225600000],dtype=np.int64),np.zeros((1,6)),h,a)
if __name__=='__main__':unittest.main()
