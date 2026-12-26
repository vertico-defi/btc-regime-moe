import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import ranking5b,training5b
class Ranking(unittest.TestCase):
 def test_sparse_ties_and_window_guard(self):
  lo,hi=training5b.bounds(1)['B_validation'];t=np.arange(lo+60000,lo+60000+180*60000,60000,dtype=np.int64);F=np.full((len(t),6),.5);S=np.zeros_like(F);y=np.arange(len(t),dtype=np.int64)%2;y=y.astype(np.float64);q=np.full((len(t),6),1/6,dtype=np.float64)
  r=ranking5b.rank(1,t,F,y,S,t,q,'short');self.assertEqual(len(r['rows']),6);self.assertEqual(r['rows'][0]['equal_tie_winner_ids'],[1,2,3,4,5,6]);self.assertIsNone(r['rows'][0]['selected_expert']);self.assertEqual(r['rows'][0]['fallback'],'equal_weights')
  bad=t.copy();bad[0]=training5b.bounds(1)['B_fit'][0]
  with self.assertRaisesRegex(ValueError,'non-B or unpurged'):ranking5b.rank(1,bad,F,y,S,bad,q,'short')
 def test_exact_posterior_join(self):
  lo,_=training5b.bounds(2)['B_fit'];t=np.arange(lo,lo+10*60000,60000,dtype=np.int64);F=np.full((10,4),.5);y=np.arange(10,dtype=float)%2;q=np.full((10,6),1/6)
  with self.assertRaisesRegex(ValueError,'timestamp mismatch'):ranking5b.rank(2,t,F,y,np.zeros_like(F),t+60000,q,'broad')
if __name__=='__main__':unittest.main()
