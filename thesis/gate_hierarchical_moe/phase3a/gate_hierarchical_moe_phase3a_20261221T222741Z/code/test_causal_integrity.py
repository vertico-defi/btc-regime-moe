"""Frozen forecasts and early actions must not depend on later inputs or labels."""
import tempfile,unittest
from pathlib import Path
import numpy as np
import torch
from mixture import gate
from routing import weights,streams
from training_data import training_rows
from paths import run_account
from forecast_scoring import score

class CausalIntegrity(unittest.TestCase):
 def test_future_features_and_labels_do_not_change_training_rows_or_earlier_routes(self):
  rng=np.random.default_rng(907);n=40;t=np.arange(n,dtype=np.int64)*60000
  f={'timestamp':t,'log_v':rng.normal(size=n),'T':rng.normal(size=n),'Z':rng.normal(size=n),'J':rng.normal(size=n),'R':rng.normal(size=n),'I':rng.integers(0,2,n),'D':rng.integers(0,2,n)}
  labels={'timestamp':t.copy(),'label_observed':np.ones(n,dtype=bool),'outcome':rng.integers(1,3,n)};hi=20*60000
  original=training_rows(f,labels,0,hi,[0,0,0],[1,1,1]);future={k:v.copy() for k,v in f.items()};altered={k:v.copy() for k,v in labels.items()}
  for k in ('log_v','T','Z','J','R'):future[k][20:]+=1000
  altered['label_observed'][20:]=False;altered['outcome'][20:]=0
  same=training_rows(future,altered,0,hi,[0,0,0],[1,1,1])
  for k in ('timestamp','X','h','target'):np.testing.assert_array_equal(original[k],same[k])
  h=rng.normal(size=(n,5));bank=rng.uniform(.1,.9,size=(n,4));h2=h.copy();bank2=bank.copy();h2[20:]+=1000;bank2[20:]=1-bank2[20:]
  model=gate(1,42,'N')
  with torch.no_grad():model[-1].weight.copy_(torch.arange(32,dtype=torch.float64).reshape(4,8)/100)
  w=weights(model,h);w2=weights(model,h2);p,g,_=streams(bank,np.full(n,.5),np.full(n,.5),w,w,np.full(4,.25));q,g2,_=streams(bank2,np.full(n,.5),np.full(n,.5),w2,w2,np.full(4,.25))
  np.testing.assert_array_equal(w[:20],w2[:20]);np.testing.assert_array_equal(g[:20],g2[:20])
  for arm in p:np.testing.assert_array_equal(p[arm][:20],q[arm][:20])
 def test_future_prices_and_scoring_availability_do_not_change_earlier_actions(self):
  lo=1672531200000;hi=lo+86400000;cut=lo+12*3600000;t=np.arange(lo,hi,60000,dtype=np.int64);b=np.full(len(t),.4);p=np.full(len(t),.5);p[1]=.7;p[13]=.4;groups=np.zeros(len(t),dtype=np.int8);grid=np.full(864000,100.);grid[775:]=101.;future=grid.copy();future[(cut-lo)//100:]*=1.2
  outcome=np.zeros(len(t),dtype=np.int8);observed=np.ones(len(t),dtype=bool)
  a,_=score(b,p,outcome,observed,cutoff=.15);c,_=score(b,p,outcome,~observed,cutoff=.15)
  self.assertNotEqual(a['observed'],c['observed'])
  def replay(path,prices,availability):
   # Scoring availability is intentionally not an input to the trading path.
   del availability
   return run_account(path,(1,42,'N'),'causal-fixture',pilot=True,lo=lo,hi=hi,guard_end=1704067200000,t=t,b=b,p=p,groups=groups,grid=prices,cutoff=.15,decimal_direction=lambda a,b:0)
  with tempfile.TemporaryDirectory() as tmp:
   _,first,_,_=replay(Path(tmp)/'first',grid,observed);_,changed,_,_=replay(Path(tmp)/'changed',future,~observed)
   early=t<cut
   for k in ('timestamp','B','direction','group','scheduled','flat_opportunity','position','pending','order','equity'):np.testing.assert_array_equal(first[k][early],changed[k][early],err_msg=k)
if __name__=='__main__':unittest.main()
