"""Immutable-stage, interruption and corruption unit tests."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import store5b
import numpy as np
class Store(unittest.TestCase):
 def test_commit_and_resume(self):
  with tempfile.TemporaryDirectory() as td:
   folder=Path(td)/'unit';binding={'fold':1,'inputs':['abc']};payload={'gain':.5};self.assertIsNone(store5b.verify(folder,'expert','E1',binding));store5b.commit(folder,'expert','E1',binding,payload);self.assertEqual(store5b.verify(folder,'expert','E1',binding),payload);store5b.commit(folder,'expert','E1',binding,payload)
   with self.assertRaises(ValueError):store5b.verify(folder,'expert','E1',{'fold':2})
   (folder/'payload.json').write_text('{}')
   with self.assertRaises(ValueError):store5b.verify(folder,'expert','E1',binding)
 def test_incomplete_artifact_recovered_and_mismatch_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   folder=Path(td)/'unit';folder.mkdir();(folder/'binding.json').write_bytes(store5b.encode({'x':1}));self.assertIsNone(store5b.verify(folder,'expert','E1',{'x':1}));store5b.commit(folder,'expert','E1',{'x':1},{'gain':0});self.assertEqual(store5b.verify(folder,'expert','E1',{'x':1})['gain'],0)
   with self.assertRaises(ValueError):store5b.commit(folder,'expert','E1',{'x':1},{'gain':1})
 def test_symlink_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   folder=Path(td)/'unit';store5b.commit(folder,'expert','E1',{'x':1},{'gain':0});p=folder/'payload.json';p.unlink();p.symlink_to(folder/'binding.json')
   with self.assertRaises(ValueError):store5b.verify(folder,'expert','E1',{'x':1})
 def test_array_commit_and_corruption(self):
  with tempfile.TemporaryDirectory() as td:
   folder=Path(td)/'bc';binding={'source':'abc'};v={'t':np.array([1,2],dtype='i8'),'p':np.full((2,6),.5)}
   self.assertIsNone(store5b.verify_arrays(folder,'bc','fold1',binding));store5b.commit_arrays(folder,'bc','fold1',binding,v)
   self.assertTrue(np.array_equal(store5b.verify_arrays(folder,'bc','fold1',binding)['p'],v['p']))
   store5b.commit_arrays(folder,'bc','fold1',binding,v)
   with self.assertRaises(ValueError):store5b.verify_arrays(folder,'bc','fold1',{'source':'other'})
   with (folder/'arrays.npz').open('ab') as f:f.write(b'tamper')
   with self.assertRaises(ValueError):store5b.verify_arrays(folder,'bc','fold1',binding)
 def test_compressed_account_arrays_roundtrip(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'account';a={'trades':np.array([(4,'hit')],dtype=[('i','i8'),('reason','U7')]),'daily':np.zeros(365)}
   store5b.commit_arrays(p,'annual','key',{'design':'a'},a,compress=True)
   b=store5b.verify_arrays(p,'annual','key',{'design':'a'})
   self.assertTrue(all(np.array_equal(a[k],b[k]) for k in a))
if __name__=='__main__':unittest.main()
