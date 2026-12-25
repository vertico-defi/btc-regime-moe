import unittest
import numpy as np
from mixture4a import expert,gate
from model_inputs4a import inputs,training_scalers
from forecasts4a import routed,calibrations
class Forecasts(unittest.TestCase):
 def test_shared_bank_and_zero_breakout(self):
  rng=np.random.default_rng(4);n=20;x=rng.normal(size=(n,9));h=rng.normal(size=(n,5));u=rng.normal(size=(n,8));l=rng.normal(size=(n,8));mask=np.arange(n)<15
  views=inputs(x,h,u,l,training_scalers(x,u,l,mask))
  banks={name:[expert(1,42,'E'+str(i),c) for i in range(1,5)] for name,c in [('B0','X0'),('B1','X1'),('B3','X3')]}
  gates={(c,a):gate(1,42,a,c) for c in ('X0','X1','X2','X3') for a in ('A','N')}
  b=np.linspace(0,1,n);out=routed(views,banks,gates,b)
  self.assertIs(out[('X1','F')],out[('X2','F')]);self.assertIs(out[('X1','A')]['P'],out[('X2','N')]['P'])
  np.testing.assert_array_equal(out[('X0','N')]['joint'][0],[0.,0.,1.])
  y=np.arange(n)%2;cal=calibrations(out,y,mask);self.assertIs(cal[('X1','F')],cal[('X2','F')]);self.assertEqual(len(cal),12)
