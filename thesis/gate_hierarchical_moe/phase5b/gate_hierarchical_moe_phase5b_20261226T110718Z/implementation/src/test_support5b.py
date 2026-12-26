import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import support5b as s
class Support(unittest.TestCase):
 def test_support_thresholds_and_shared_state_coverage(self):
  n=120;t=np.arange(n,dtype=np.int64)*86400000;y=np.arange(n)%2;q=np.zeros((n,6));q[:,0]=1
  rows=s.support(t,y,q);self.assertTrue(rows[0]['supported']);self.assertFalse(rows[1]['supported']);self.assertEqual(rows[0]['active_days'],120)
  selected=np.array([1,0,0,0,0,0],bool);other=np.zeros(6,bool)
  c=s.coverage(q,selected,other);self.assertEqual(c['selection_mass_share'],1.);self.assertEqual(c['selection_and_evaluation_mass_share'],0.)
 def test_empty_and_sparse_are_visible(self):
  q=np.empty((0,6));rows=s.support(np.array([],dtype=np.int64),np.array([],dtype=int),q);self.assertTrue(all(not r['supported'] for r in rows));self.assertIsNone(s.coverage(q,np.zeros(6,bool))['selection_mass_share'])
if __name__=='__main__':unittest.main()
