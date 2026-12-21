import unittest
import numpy as np
from replay_adapter import replay_arrays
class ReplayAdapterTest(unittest.TestCase):
 def test_no_trades(self):
  lo=1672531200000;hi=lo+86400000;grid=np.full((hi-lo)//100,100.);t=np.array([lo+60000],dtype=np.int64)
  r,tr=replay_arrays(1,42,'T',t,np.array([.1]),np.array([.9]),np.array([0]),grid,.2,lo,hi,hi,lambda a,b:0,pilot=True)
  self.assertEqual(len(r['trades']),0);self.assertEqual(r['equity'],1.);self.assertFalse(tr['order'][0])
 def test_entry_and_barrier(self):
  lo=1672531200000;hi=lo+86400000;grid=np.full((hi-lo)//100,100.);grid[605:]=101.;t=np.array([lo+60000],dtype=np.int64)
  r,tr=replay_arrays(1,42,'T',t,np.array([.9]),np.array([.9]),np.array([0]),grid,.2,lo,hi,hi,lambda a,b:0,pilot=True)
  self.assertEqual(len(r['trades']),1);self.assertEqual(r['trades'][0]['reason'],'hit');self.assertTrue(tr['order'][0])
if __name__=='__main__':unittest.main()
