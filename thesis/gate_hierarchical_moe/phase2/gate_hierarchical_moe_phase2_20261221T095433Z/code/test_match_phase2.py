import unittest
import numpy as np
from replay_adapter import replay_arrays
from match_phase2 import match
class MatchTest(unittest.TestCase):
 def test_common_and_unique(self):
  lo=1672531200000;hi=lo+86400000;grid=np.full(864000,100.);grid[775:]=101.;t=np.arange(lo,hi,60000,dtype=np.int64);b=np.full(len(t),.4);g=np.zeros(len(t),dtype=np.int8);p=np.full(len(t),.5);p[1]=.7;p[13]=.4;q=np.full(len(t),.5);q[1]=.7
  a,ta=replay_arrays(1,42,'N',t,b,p,g,grid,.15,lo,hi,1704067200000,lambda a,b:0,pilot=True);z,tz=replay_arrays(1,42,'A',t,b,q,g,grid,.15,lo,hi,1704067200000,lambda a,b:0,pilot=True);s,rows,ex=match('N','A',a,z,ta,tz,.15);self.assertEqual((s['common'],s['left_only'],s['right_only']),(1,1,0));self.assertEqual(ex['counterpart_screen'],'blocked');self.assertEqual(sum(r['trades'] for r in rows),2)
 def test_identical_no_trades(self):
  lo=1672531200000;hi=lo+86400000;grid=np.full(864000,100.);t=np.array([lo+60000]);b=np.array([.1]);p=np.array([.5]);g=np.array([0]);a,tr=replay_arrays(1,42,'N',t,b,p,g,grid,.2,lo,hi,hi,lambda a,b:0,pilot=True);s,rows,e=match('N','N0',a,a,tr,tr,.2);self.assertEqual(s['log_difference'],0);self.assertEqual(rows,[]);self.assertIsNone(e)
if __name__=='__main__':unittest.main()
