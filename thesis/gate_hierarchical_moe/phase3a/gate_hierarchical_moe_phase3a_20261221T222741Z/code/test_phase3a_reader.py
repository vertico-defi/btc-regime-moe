import tempfile,unittest
from pathlib import Path
import numpy as np
import engine
from phase3a_reader import read_phase3a
from replay_adapter import replay_arrays
class Phase3aReaderTest(unittest.TestCase):
 def test_nonempty_and_corrupt_marker(self):
  lo=1672531200000;hi=lo+86400000;guard=1704067200000;t=np.arange(lo,hi,60000,dtype=np.int64);b=np.full(len(t),.4);p=np.full(len(t),.5);p[1]=.7;p[13]=.4;g=np.zeros(len(t),np.int8);g[:100]=3;grid=np.full(864000,100.);grid[775:]=101.;kw=dict(pilot=True,lo=lo,hi=hi,guard_end=guard,t=t,b=b,p=p,groups=g,grid=grid,cutoff=.15,decimal_direction=lambda a,b:0)
  r,tr=replay_arrays(1,42,'E1',t,b,p,g,grid,.15,lo,hi,guard,lambda a,b:0,pilot=True);self.assertEqual([x['reason'] for x in r['trades']],['hit','timeout'])
  with tempfile.TemporaryDirectory() as d:
   engine.save(Path(d),r,tr,'fixture');rr,_,receipt=read_phase3a(d,(1,42,'E1'),'fixture',**kw);self.assertEqual(receipt['status'],'pass');self.assertEqual(rr['cell'],'phase3a')
   with self.assertRaises(ValueError):read_phase3a(d,(1,42,'E1'),'other',**kw)
   q=Path(d)/'decision_trace.npz';q.write_bytes(q.read_bytes()+b' ')
   with self.assertRaises(ValueError):read_phase3a(d,(1,42,'E1'),'fixture',**kw)
if __name__=='__main__':unittest.main()
