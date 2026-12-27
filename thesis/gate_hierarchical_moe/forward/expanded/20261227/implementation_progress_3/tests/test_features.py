import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from features4a import book_features,price_features
class Features(unittest.TestCase):
 def test_previous_minute(self):
  q=book_features([100,2,102,3],[100,1,102,1]);self.assertEqual(q.shape,(8,));self.assertAlmostEqual(q[0],-.2);self.assertAlmostEqual(q[5],-.2)
 def test_bad_books_rejected(self):
  with self.assertRaises(ValueError):book_features([100,0,102,3],[100,1,102,1])
 def test_causal_window_and_shape(self):
  x=np.linspace(4,4.1,31);self.assertEqual(price_features(x).shape,(8,))
  with self.assertRaises(ValueError):price_features(x[:-1])
if __name__=='__main__':unittest.main()

class Clock(unittest.TestCase):
 def test_full_warmup_and_gap(self):
  from features import Clock
  c=Clock([0,0,0],[1,1,1]);last=None
  for t in range(0,1800100,100):
   q={'bid':'100','ask':'102','bid_size':'1','ask_size':'2','mid':'101','exchange_ms':t,'receive_ms':t}
   last=c.tick(t,q)
  self.assertIsNotNone(last);self.assertEqual(last['timestamp_ms'],1800000);self.assertEqual(last['X0'].shape,(9,));self.assertEqual(last['L1'].shape,(8,));self.assertEqual(last['signals'].shape,(6,))
  self.assertIsNone(c.tick(1800100,None));self.assertEqual(c.streak,0)
