"""Independent deliberately simple scalar cash-ledger reference."""
import unittest
import numpy as np
from simulator import replay

def reference(prices,signals,threshold):
 cash=1.;qty=0.;state=0;entry=0.;end=0;order=None;gapped=False;trades=[];closed=False
 for i,x in enumerate(prices):
  if not np.isfinite(x) or x<=0:
   if state:gapped=True
   if order and order[0]=='open' and i==order[1]:order=None
   continue
  closed=False
  if state and gapped:
   cash+=qty*x;trades.append((i,'gap'));state=0;qty=0.;order=None;gapped=False;closed=True
  if order and i==order[1]:
   typ,_,side,why=order;order=None
   if typ=='open':
    equity=cash;state=side;qty=side*equity/x;cash-=qty*x;entry=x;end=i+6000
   else:
    cash+=qty*x;qty=0.;state=0;trades.append((i,why));closed=True
  if state and order is None and i<end+1:
   if x>=entry*1.005 or x<=entry*.995:order=('close',i+1,0,'hit')
   elif i==end:order=('close',i+1,0,'timeout')
  if not state and order is None and not closed and i in signals and i+6002<len(prices):
   b,d=signals[i];side=1 if b>=threshold and d>=.55 else -1 if b>=threshold and d<=.45 else 0
   if side:order=('open',i+1,side,None)
 return cash+qty*prices[-1],trades

class IndependentReplay(unittest.TestCase):
 def test_random_paths(self):
  rng=np.random.default_rng(42)
  for n in range(25):
   p=np.round(100*np.exp(np.cumsum(rng.normal(0,.00015,15000))),8);signals={i:(.8,.9 if rng.random()<.5 else .1) for i in range(0,8000,60)}
   a=replay(p,signals,.5);e,t=reference(p,signals,.5)
   self.assertTrue(a['complete']);self.assertAlmostEqual(a['equity'],e,places=10);self.assertEqual([(x['exit_slot'],x['reason']) for x in a['trades']],t)
if __name__=='__main__':unittest.main()
