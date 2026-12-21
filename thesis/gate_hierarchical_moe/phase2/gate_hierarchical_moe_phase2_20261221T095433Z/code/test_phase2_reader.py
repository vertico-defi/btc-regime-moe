import json,tempfile,unittest
from pathlib import Path
import numpy as np
import engine
from replay_adapter import replay_arrays
from phase2_reader import read_phase2
class ReaderTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.dir=Path(self.tmp.name);self.lo=1672531200000;self.hi=self.lo+86400000;self.guard=1704067200000;self.t=np.arange(self.lo,self.hi,60000,dtype=np.int64);self.b=np.full(len(self.t),.4);self.group=np.zeros(len(self.t),np.int8);self.group[:100]=3;self.grid=np.full(864000,100.);self.grid[775:]=101.;self.p=np.full(len(self.t),.5);self.kw=dict(pilot=True,lo=self.lo,hi=self.hi,guard_end=self.guard,t=self.t,b=self.b,p=self.p,groups=self.group,grid=self.grid,cutoff=.15,decimal_direction=lambda a,b:0)
 def tearDown(self):self.tmp.cleanup()
 def make(self,name):
  r,tr=replay_arrays(1,42,name,self.t,self.b,self.p,self.group,self.grid,.15,self.lo,self.hi,self.guard,lambda a,b:0,pilot=True);engine.save(self.dir,r,tr,'fixture');return r
 def read(self,name,**changes):
  kw=dict(self.kw);kw.update(changes);return read_phase2(self.dir,(1,42,name),'fixture',**kw)
 def test_flat(self):
  self.assertEqual(len(self.make('M')['trades']),0);self.read('M')
 def test_two_fills_and_binding(self):
  self.p[1]=.7;self.p[13]=.4;r=self.make('T');self.assertEqual(len(r['trades']),2);self.assertEqual([x['reason'] for x in r['trades']],['hit','timeout']);self.read('T')
  for kw in ({'pilot':False},{'guard_end':self.guard-100},{'p':np.zeros_like(self.p)},{'b':np.zeros_like(self.b)},{'groups':np.ones_like(self.group)}):
   with self.assertRaises((ValueError,AssertionError)):self.read('T',**kw)
 def test_wrong_key_and_fingerprint(self):
  self.make('M')
  with self.assertRaises(ValueError):self.read('T')
  with self.assertRaises(ValueError):read_phase2(self.dir,(1,42,'M'),'other',**self.kw)
 def test_corruption_and_interruption(self):
  self.make('M');marker=self.dir/'COMMIT.json';saved=marker.read_bytes();marker.unlink()
  with self.assertRaises(FileNotFoundError):self.read('M')
  marker.write_bytes(saved);f=self.dir/'COMPLETE.json';data=f.read_bytes();f.write_bytes(data+b' ')
  with self.assertRaises(ValueError):self.read('M')
  f.write_bytes(data);q=self.dir/'decision_trace.npz';data=q.read_bytes();q.write_bytes(data+b' ')
  with self.assertRaises(ValueError):self.read('M')
if __name__=='__main__':unittest.main()
