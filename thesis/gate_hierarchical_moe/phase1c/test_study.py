import unittest,numpy as np
from study import gain,mixfit,calcscore,clusters,boundaries
class Checks(unittest.TestCase):
 def test_boundary_zero(self):self.assertEqual(gain(np.ones(4),np.zeros(4))['gain'],0.)
 def test_positive_optimum(self):self.assertGreater(gain(np.array([1.,1.,-1.,-1.]),np.array([1.,1.,0.,1.]))['gain'],0)
 def test_neutral_identification(self):
  x=mixfit(np.array([.7,.3]),np.array([.5,.5]),np.array([1.,0.]));self.assertEqual(x['status'],'neutral_unidentified');self.assertEqual(x['S_W_loss'],x['R_W_loss'])
 def test_nesting(self):
  z=mixfit(np.array([.7,.3,.6,.4]),np.array([.2,.7,.4,.6]),np.array([1.,0.,1.,0.]));self.assertLessEqual(z['R_W_loss'],z['S_W_loss']+1e-10)
 def test_empty(self):self.assertEqual(gain([],[])['status'],'empty');self.assertEqual(calcscore([],[])['n'],0)
 def test_manual(self):self.assertAlmostEqual(calcscore([.8],[1])['log_loss'],-np.log(.8))
 def test_clusters(self):self.assertEqual(clusters(np.array([0,600000,1200001]))[:2],(2,2))
 def test_boundaries(self):self.assertEqual(boundaries(0,1000),(0,680,850,1000))
if __name__=='__main__':unittest.main()
