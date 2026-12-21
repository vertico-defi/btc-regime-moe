import unittest,numpy as np
from evaluation import sharpe,paired_block,class_metrics
class TestEvaluation(unittest.TestCase):
 def test_sharpe_undefined(self):self.assertTrue(np.isnan(sharpe(np.zeros(20))))
 def test_perfect(self):self.assertEqual(class_metrics([0,2],[[1,0,0],[0,0,1]])['brier'],0)
 def test_pairing(self):
  rng=np.random.default_rng(42);x=rng.normal(size=(30,3));r=paired_block([x],[x],draws=20);self.assertEqual(r['estimate'],0);self.assertEqual(r['lower'],0);self.assertEqual(r['valid'],20)
if __name__=='__main__':unittest.main()
