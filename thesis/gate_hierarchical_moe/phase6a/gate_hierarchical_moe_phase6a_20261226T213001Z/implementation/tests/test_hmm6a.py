import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase6a_runner/src'))
import hmm6a
class HMM(unittest.TestCase):
 def test_suffix_and_gap_reset(self):
  t=np.array([0,60000,120000,240000,300000],dtype=np.int64);x=np.arange(10,dtype=float).reshape(5,2)/4;mu=np.arange(12,dtype=float).reshape(6,2)/9;var=np.ones((6,2));T=np.eye(6)*.7+np.ones((6,6))*.05;pi=np.full(6,1/6)
  a=hmm6a.forward(t,x,mu,var,T,pi);xx=x.copy();xx[3:]+=10;b=hmm6a.forward(t,xx,mu,var,T,pi)
  self.assertTrue(np.array_equal(a[:3],b[:3]));self.assertTrue(np.array_equal(a[3:],hmm6a.forward(t[3:],x[3:],mu,var,T,pi)))
 def test_duplicate_rejected(self):
  with self.assertRaises(ValueError):hmm6a.forward([0,0],np.zeros((2,2)),np.zeros((6,2)),np.ones((6,2)),np.eye(6),np.ones(6)/6)
