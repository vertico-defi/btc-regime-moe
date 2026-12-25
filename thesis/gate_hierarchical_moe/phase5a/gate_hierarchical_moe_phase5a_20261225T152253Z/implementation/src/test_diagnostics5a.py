"""Synthetic state and complementarity diagnostics checks."""
import unittest
from datetime import datetime,timezone
import numpy as np
import expert_diagnostics5a,hmm5a,regime_diagnostics5a

def ms(y,m,d=1):return int(datetime(y,m,d,tzinfo=timezone.utc).timestamp()*1000)
class DiagnosticTests(unittest.TestCase):
 def test_expert_pairs_and_sealed_rank(self):
  t=ms(2023,1)+np.arange(100,dtype=np.int64)*60000;y=np.tile([1,2],50).astype(np.int8);obs=np.ones(100,bool);P=np.full((100,4),.5);P[:,0]=np.where(y==1,.9,.1);q=np.full((100,6),1/6);b=np.full(100,.3);common=np.ones(100,bool);ranks=[{'state':k,'supported':True,'selected_expert':1} for k in range(6)]
  out=expert_diagnostics5a.summarize(t,P,q,y,obs,b,common,ranks)
  self.assertEqual(len(out['pairs']),6);self.assertEqual(len(out['states']),18);self.assertEqual(len(out['screens']),3)
  self.assertLess(out['screens'][0]['expert_log_loss'][0],out['screens'][0]['equal_log_loss']);self.assertGreater(out['screens'][0]['loo_benefit'][0],0)
 def test_fold_specific_blocks_and_resets(self):
  t=np.array([ms(2022,1,2),ms(2022,7,5),ms(2022,8,2),ms(2022,10,20),ms(2022,11,2),ms(2023,1,2)],dtype=np.int64);raw=np.arange(12,dtype=float).reshape(6,2);q=np.full((6,6),1/6);reset=np.ones(6,bool)
  out=regime_diagnostics5a.summarize(1,t,raw,q,reset,hmm5a.initial(0));self.assertEqual([x['block'] for x in out['blocks']],['A_fit','A_validation','B_fit','B_validation','C','E']);self.assertEqual(len(out['gaussian_bhattacharyya_overlap']),6)
