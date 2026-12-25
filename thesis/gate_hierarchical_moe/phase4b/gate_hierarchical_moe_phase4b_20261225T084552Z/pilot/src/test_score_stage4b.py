"""Synthetic verification that real E outcome reads are locked to annual completion."""
import tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import annual_lock4b,score_stage4b
from cross_keys import Key
class ScoreLock(unittest.TestCase):
 def data(self):
  t=np.arange(4,dtype=np.int64)*60000+1672531200000;b=np.array([.2,.3,.1,.4]);P=np.full((4,4),.6);w=np.full((4,4),.25);p=np.sum(P*w,axis=1)
  return SimpleNamespace(t=t,b=b,P=P),dict(timestamp=t,B=b,p=p,weights=w)
 def test_locked_before_reader_and_aggregates(self):
  E,pred=self.data();k=Key(1,42,43,'X1','A');state=[]
  def lock(root,d):state.append('lock');return {'sha256':'a'*64,'design_sha256':d,'counts':{'accounts':108,'inherited':36,'new':72,'daily':39456}}
  def labels(t,lo,end,e_start):
   self.assertEqual(state,['lock']);state.append('labels')
   return dict(timestamp=t.copy(),observed=np.ones(len(t),bool),outcome=np.array([1,2,1,2],dtype='i1'),prefix_sha256='b'*64,prefix_bytes=10)
  def scorer(b,p,y,obs,subset=None,cutoff=None):
   return {'observed':int(subset.sum())},[{'kind':'direction','count':int(subset.sum()),'mean_probability':.6,'observed_fraction':.5,'bin':6}]
  with tempfile.TemporaryDirectory() as td,patch.object(annual_lock4b,'verify',side_effect=lock):
   r=score_stage4b.run(Path(td),k,E,pred,slope=1.,b_by_seed={42:E,43:E,44:E},best_epoch=3,design_sha256='d'*64,bindings={'forecast_commit_sha256':'c'*64,'account_commit_sha256':'e'*64},labels_reader=labels,scorer=scorer,guard=lambda:True)
   self.assertEqual(state,['lock','labels']);self.assertEqual(r['result']['annual_lock_sha256'],'a'*64)
   self.assertEqual(len(r['result']['prediction']),6);self.assertEqual(len(r['result']['expert_prediction']),12)
   self.assertTrue((Path(td)/r['path']).is_file())
 def test_missing_annual_lock_never_reads_labels(self):
  E,pred=self.data();k=Key(1,42,43,'X1','A')
  def labels(*a):raise AssertionError('E labels accessed despite missing lock')
  with tempfile.TemporaryDirectory() as td,patch.object(annual_lock4b,'verify',side_effect=ValueError('not complete')):
   with self.assertRaisesRegex(ValueError,'not complete'):
    score_stage4b.run(Path(td),k,E,pred,slope=1.,b_by_seed={42:E,43:E,44:E},best_epoch=3,design_sha256='d'*64,bindings={'forecast_commit_sha256':'c'*64,'account_commit_sha256':'e'*64},labels_reader=labels,scorer=lambda *a,**kw:None,guard=lambda:True)
