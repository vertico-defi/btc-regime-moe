import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import engine
from phase2_paths import run_account
class PathTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.lo=1672531200000;self.hi=self.lo+86400000;self.guard=1704067200000;t=np.arange(self.lo,self.hi,60000,dtype=np.int64);b=np.full(len(t),.4);p=np.full(len(t),.5);p[1]=.7;p[13]=.4;groups=np.zeros(len(t),dtype=np.int8);groups[:100]=3;grid=np.full(864000,100.);grid[775:]=101.;self.kw=dict(pilot=True,lo=self.lo,hi=self.hi,guard_end=self.guard,t=t,b=b,p=p,groups=groups,grid=grid,cutoff=.15,decimal_direction=lambda a,b:0)
 def tearDown(self):self.tmp.cleanup()
 def test_resume_and_existing_verified(self):
  ref,rt,_,_=run_account(self.root/'continuous',(1,42,'T'),'fixture',**self.kw)
  with self.assertRaises(InterruptedError):run_account(self.root/'restart',(1,42,'T'),'fixture',interrupt_after_trace=True,**self.kw)
  r,tr,receipt,cached=run_account(self.root/'restart',(1,42,'T'),'fixture',**self.kw);self.assertFalse(cached);self.assertEqual(receipt['status'],'pass');self.assertEqual(len(list((self.root/'quarantine').iterdir())),1)
  for k in ('trades','events','daily_returns','turnover','equity','minimum_equity','maximum_equity'):self.assertEqual(engine.clean(ref[k]),engine.clean(r[k]))
  for k in rt:np.testing.assert_array_equal(rt[k],tr[k])
  with patch('phase2_paths.replay_arrays',side_effect=AssertionError('should not replay')):
   _,_,_,cached=run_account(self.root/'restart',(1,42,'T'),'fixture',**self.kw);self.assertTrue(cached)
 def test_corrupted_committed_result_is_not_replayed(self):
  dest=self.root/'account';run_account(dest,(1,42,'T'),'fixture',**self.kw);p=dest/'COMPLETE.json';p.write_bytes(p.read_bytes()+b' ')
  with self.assertRaises(ValueError):run_account(dest,(1,42,'T'),'fixture',**self.kw)
  self.assertFalse((self.root/'quarantine').exists())
if __name__=='__main__':unittest.main()
