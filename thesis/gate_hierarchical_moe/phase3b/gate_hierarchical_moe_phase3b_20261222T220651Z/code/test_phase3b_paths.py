import tempfile,unittest
from pathlib import Path
import numpy as np
from phase3b_paths import run_account
class ReplayTest(unittest.TestCase):
 def test_phase3b_identity_and_interrupted_recovery(self):
  lo=1672531200000;hi=lo+86400000;t=np.arange(lo,hi,60000,dtype=np.int64);b=np.full(len(t),.4);p=np.full(len(t),.5);p[1]=.7;groups=np.zeros(len(t),dtype=np.int8);grid=np.full(864000,100.);grid[775:]=101.;kw=dict(pilot=True,lo=lo,hi=hi,guard_end=1704067200000,t=t,b=b,p=p,groups=groups,grid=grid,cutoff=.15,decimal_direction=lambda a,b:0)
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);r,tr,receipt,_=run_account(root/'original',(1,42,'Nj'),'test-only',**kw)
   self.assertEqual((r['cell'],r['mode'],receipt['status']),('phase3b','phase3b','pass'))
   with self.assertRaises(InterruptedError):run_account(root/'restart',(1,42,'Nj'),'test-only',interrupt_after_trace=True,**kw)
   s,trace,receipt,_=run_account(root/'restart',(1,42,'Nj'),'test-only',**kw)
   for k in ('trades','events','daily_returns','equity','turnover'):self.assertEqual(r[k],s[k])
   for k in tr:np.testing.assert_array_equal(tr[k],trace[k])
   self.assertTrue(list((root/'quarantine').iterdir()))
if __name__=='__main__':unittest.main()
