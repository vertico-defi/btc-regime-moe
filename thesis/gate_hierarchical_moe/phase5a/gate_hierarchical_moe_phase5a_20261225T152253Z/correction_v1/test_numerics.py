import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import numerics as n
class AnnualChecks(unittest.TestCase):
 def setUp(self):
  t,i,j,c,a=np.indices((5,3,3,2,2));self.d=(1+t+7*i+19*j+53*c+101*a)*1e-5
 def test_nine_distinct(self):
  x,m=n.annual(self.d,1,1);y=n.annual_reference(self.d,1,1);np.testing.assert_allclose(x,y,rtol=0,atol=1e-14);self.assertEqual(len(set(x.flat)),9);self.assertAlmostEqual(m,float(y.mean()))
 def test_seed_permutations(self):
  for c in range(2):
   for a in range(2):
    _,base=n.annual(self.d,c,a)
    for i,j in (((2,0,1),(1,2,0)),((1,0,2),(2,1,0))):
     _,value=n.annual(self.d[:,i,:,:,:][:,:,j,:,:],c,a);self.assertAlmostEqual(base,value,places=14)
 def test_old_slice_is_rejected(self):
  d=self.d;wrong=np.prod(1+d[:,:,1,1],axis=0)-1;self.assertEqual(wrong.shape,(3,2));x,_=n.annual(d,1,1);self.assertNotAlmostEqual(float(wrong.mean()),float(x.mean()),places=10)
 def test_nonfinite_and_bad_shape(self):
  d=self.d.copy();d[0,0,0,0,0]=np.nan
  with self.assertRaises(ValueError):n.annual(d,0,0)
  with self.assertRaises(ValueError):n.annual(self.d[:,:,:2],0,0)
if __name__=='__main__':unittest.main()
