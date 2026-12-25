"""Synthetic B-validation-only expert rankings and support rules."""
import unittest
from datetime import datetime,timezone
import numpy as np
import ranking5a

class RankingTests(unittest.TestCase):
 def test_supported_and_unsupported_states(self):
  lo=int(datetime(2022,10,19,tzinfo=timezone.utc).timestamp()*1000);t=np.array([lo+d*86400000+i*60000 for d in range(12) for i in range(40)],dtype=np.int64);y=(np.arange(len(t))%2).astype(np.float64);P=np.full((len(t),4),.5);P[:,0]=np.where(y==1,.9,.1);q=np.tile([.5,.1,.1,.1,.1,.1],(len(t),1)).astype(np.float64)
  result=ranking5a.rank(1,t,P,y,t,q);self.assertEqual(result['scope'],'B_validation_only');self.assertEqual(result['rows'][0]['selected_expert'],1);self.assertTrue(result['rows'][0]['supported']);self.assertTrue(all(not r['supported'] and r['fallback']=='equal_weights' for r in result['rows'][1:]))
 def test_evaluation_clock_is_rejected(self):
  t=np.array([1672531200000],dtype=np.int64);P=np.full((1,4),.5);y=np.array([1.]);q=np.full((1,6),1/6)
  with self.assertRaises(ValueError):ranking5a.rank(1,t,P,y,t,q)
