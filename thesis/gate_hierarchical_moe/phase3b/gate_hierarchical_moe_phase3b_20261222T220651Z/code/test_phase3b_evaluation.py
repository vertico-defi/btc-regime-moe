import tempfile,unittest
from pathlib import Path
import numpy as np
from phase3b_paths import run_account
from phase3b_evaluate import entry_counts,probability_shifts
from phase3b_match import match
from phase3b_context import context_rows
class EvaluationTest(unittest.TestCase):
 def test_real_synthetic_account_attribution_and_matching(self):
  lo=1672531200000;hi=lo+86400000;t=np.arange(lo,hi,60000,dtype=np.int64);b=np.full(len(t),.4);p=np.full(len(t),.5);p[1]=.7;groups=np.zeros(len(t),dtype=np.int8);grid=np.full(864000,100.);grid[775:]=101.;kw=dict(pilot=True,lo=lo,hi=hi,guard_end=1704067200000,t=t,b=b,p=p,groups=groups,grid=grid,cutoff=.15,decimal_direction=lambda a,b:0)
  with tempfile.TemporaryDirectory() as d:
   r,tr,_,_=run_account(Path(d)/'account',(1,42,'Nj'),'test-only',**kw);rows=entry_counts({},r,tr,.15);summary,_,_=match('Nj','Aj',r,r,tr,tr,.15)
   self.assertEqual(len(rows),6);self.assertEqual(rows[0]['fills'],len(r['trades']));self.assertEqual(summary['left_only'],0);self.assertEqual(summary['right_only'],0)
 def test_context_and_probability_decomposition(self):
  n=8;bank=np.tile([.3,.4,.6,.7],(n,1));h=np.zeros((n,5));keep=np.ones(n,bool);obs=np.ones(n,bool);y=np.array([1,2]*4);weights=np.full((n,4),.25);c=context_rows({},'E',h,bank,weights,np.arange(n),[2,5],[[0,1]]*3,keep,obs,y)
  self.assertTrue(c);self.assertEqual(sum(r['hit_support'] for r in c if r['context']=='I'),n)
  data={'p_Ff':bank.mean(axis=1),'P_Aj':bank,'P_Nj':bank}
  for arm in ('Aj','Nj','Nf','Fj','Sj','U','Af'):data['p_'+arm]=bank.mean(axis=1)
  result=probability_shifts(data,{'all':keep},{})
  for r in result:self.assertEqual(r.get('mean_abs_change',0),0)
if __name__=='__main__':unittest.main()
