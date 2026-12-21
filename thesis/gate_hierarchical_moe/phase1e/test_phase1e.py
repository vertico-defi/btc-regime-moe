import unittest,numpy as np,pandas as pd
from prepare import directions
class Models(unittest.TestCase):
 def test_model_constraints(self):
  names=['trend_all','trend_disagree','trend_agree','trend_disagree_low','trend_disagree_high','trend_agree_low','trend_agree_high','Q_displacement_continuation'];c=pd.DataFrame({'gain':[.1,.2,0,.3,.1,0,0,.4]},index=names);T=np.array([1.,-1.,1.,0.]);Z=np.array([1.,-1.,-1.,2.]);vol=np.array([.1,.2,.1,.1]);p=directions(T,Z,vol,c,.15);self.assertEqual(p.shape,(4,5));np.testing.assert_equal(p[2:,1:3],.5);self.assertEqual(p[2,4],.5);self.assertEqual(p[3,4],.5);self.assertEqual(p[0,4],p[0,3]);self.assertEqual(p[1,4],p[1,3]);self.assertGreater(p[0,2],.5);self.assertLess(p[1,2],.5)
 def test_future_changes_do_not_change_prefix(self):
  names=['trend_all','trend_disagree','trend_agree','trend_disagree_low','trend_disagree_high','trend_agree_low','trend_agree_high','Q_displacement_continuation'];c=pd.DataFrame({'gain':[.1,.2,0,.3,.1,0,0,.4]},index=names);T=np.array([1.,-1.,2.,-3.]);Z=np.array([2.,-2.,1.,-1.]);v=np.array([.1,.2,.1,.2]);a=directions(T,Z,v,c,.15);T[2:]*=99;Z[2:]*=-23;v[2:]*=100;b=directions(T,Z,v,c,.15);np.testing.assert_array_equal(a[:2],b[:2])
 def test_sharpe_difference_identity(self):
  x=np.array([1.2,-.4,.7]);P2,Q,QD=x;self.assertAlmostEqual(P2-Q,(P2-QD)+(QD-Q))
if __name__=='__main__':unittest.main()

class ModuleSelection(unittest.TestCase):
 def test_local_replay_simulator(self):
  from pathlib import Path
  import replay_stage, simulator
  self.assertEqual(Path(simulator.__file__).resolve().parent,Path(replay_stage.__file__).resolve().parent)
