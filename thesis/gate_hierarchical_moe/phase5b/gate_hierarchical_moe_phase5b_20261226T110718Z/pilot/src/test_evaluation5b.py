"""Synthetic axis, annual-account and paired-inference regression checks."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import evaluation5b as e
class Evaluation(unittest.TestCase):
 def test_annual_axes_and_permutation(self):
  t,s,p=np.indices((7,3,14));d=(1+t+17*s+101*p)*1e-6;r=e.annual_returns(d);self.assertEqual(r.shape,(3,14))
  for i in range(3):
   for j in range(14):self.assertAlmostEqual(r[i,j],np.prod(1+d[:,i,j])-1,places=14)
  np.testing.assert_array_equal(e.annual_returns(d[:,[2,0,1],:]),r[[2,0,1],:]);np.testing.assert_array_equal(e.annual_returns(d[:,:,[13,*range(13)]]),r[:,[13,*range(13)]])
  with self.assertRaises(ValueError):e.annual_returns(d[:,:,0])
 def test_s_is_selected_by_year_before_linking(self):
  d=np.zeros((1096,3,14));x=np.ones((3,3,14,5));selected=np.array([0,2,5]);
  for y,band in enumerate(e.PARTS):
   d[band,:,selected[y]]=(y+1)*1e-6;x[y,:,selected[y],2]=(1+(y+1)*1e-6)**len(d[band]);x[y,:,:,0]=.9;x[y,:,:,1]=1.2;x[y,:,:,3]=.1;x[y,:,:,4]=2.
  sd,se=e.alias(d,x,selected)
  for y,band in enumerate(e.PARTS):np.testing.assert_array_equal(sd[band],d[band,:,selected[y]]);np.testing.assert_array_equal(se[y],x[y,:,selected[y],:])
  r=e.linked(sd[:,:,None],se[:,:,None,:]);np.testing.assert_allclose(r['gross_return'][:,0],np.prod(1+sd,axis=0)-1,rtol=0,atol=2e-10)
 def test_undefined_sharpe_and_ll(self):
  self.assertTrue(np.isnan(e.sharpe(np.zeros((12,3,15)))).all());self.assertTrue(np.isnan(e.ll01(np.array([1.,2.,3.]),np.array([2.,0.,4.]))));self.assertAlmostEqual(float(e.ll01(np.array([1.,2.,3.]),np.array([2.,2.,2.]))),1.)
 def test_contrasts_and_decomposition(self):
  s=np.arange(45,dtype=float).reshape(3,15);v=e.contrasts(s);self.assertEqual(len(v),10);self.assertAlmostEqual(v['SH07'],v['SH05']+v['SH06'])
  s[0,6]=np.nan;self.assertTrue(np.isnan(e.contrasts(s)['SH07']))
 def test_full_inference_and_flat_policy(self):
  rng=np.random.default_rng(77);d=rng.normal(0,.001,(1096,3,14));d[:,:,0]=0.;ext=np.ones((3,3,14,5));selected=np.array([0,0,0]);sums=np.zeros((1096,3));counts=np.ones((1096,3));out=e.inference(d,ext,selected,sums,counts);self.assertEqual(len(out),33)
  for x in out:
   if x['contrast'] in ('SH01','SH02'):self.assertIsNone(x['estimate']);self.assertEqual(x['valid'],0);self.assertEqual(x['undefined'],5000)
   if x['contrast']=='LL01':self.assertEqual(x['estimate'],0.);self.assertEqual(x['valid'],5000)
 def test_indices_stay_within_year_and_reproducible(self):
  for L in (3,7,14):
   a=e.sample_indices(np.random.default_rng(20261219),L);b=e.sample_indices(np.random.default_rng(20261219),L);np.testing.assert_array_equal(a,b);self.assertEqual(a.shape,(100,1096));self.assertTrue(np.all(a[:,:365]<365));self.assertTrue(np.all((a[:,365:731]>=365)&(a[:,365:731]<731)));self.assertTrue(np.all(a[:,731:]>=731))
if __name__=='__main__':unittest.main()
