import unittest
import numpy as np,pandas as pd
from phase2_evaluate import _mean,_entry_counts
from replay_adapter import replay_arrays
class EvaluateTest(unittest.TestCase):
 def test_no_seed_dropped_in_mean(self):
  df=pd.DataFrame({'arm':['M','M','M'],'seed':[42,43,44],'sharpe':[np.nan,1.,2.]});x=_mean(df,['arm']);self.assertTrue(np.isnan(x.iloc[0]['sharpe']))
 def test_flat_entry_counts(self):
  lo=1672531200000;hi=lo+86400000;t=np.array([lo+60000]);b=np.array([.1]);p=np.array([.5]);g=np.array([0]);grid=np.full(864000,100.);r,tr=replay_arrays(1,42,'M',t,b,p,g,grid,.2,lo,hi,hi,lambda a,b:0,pilot=True);rows=_entry_counts({'fold':1},r,tr,.2);self.assertEqual(rows[0]['fills'],0);self.assertEqual(rows[0]['eligible'],1);self.assertEqual(rows[0]['orders'],0)
if __name__=='__main__':unittest.main()
