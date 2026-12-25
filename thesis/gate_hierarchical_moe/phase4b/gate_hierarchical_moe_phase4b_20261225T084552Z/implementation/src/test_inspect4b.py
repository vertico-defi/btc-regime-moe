"""Synthetic local decision-inspector unit tests."""
import unittest
from types import SimpleNamespace
import numpy as np
import inspect4b
from cross_keys import Key
class Inspect(unittest.TestCase):
 def setUp(self):
  self.k=Key(1,42,43,'X2','N');self.t=np.array([1672531200000,1672531260000,1672531320000],dtype=np.int64)
  self.E=SimpleNamespace(t=self.t,b=np.array([.3,.3,.1]),P=np.full((3,4),.8),X=np.ones((3,17)),H=np.ones((3,21)))
  self.pred={'weights':np.full((3,4),.25),'p':np.full(3,.8)}
  dtype=[('index','i8'),('entry','i8'),('exit','i8'),('side','i1'),('reason','U7'),('ret','f8'),('gap_ms','i8')]
  self.a={'calls':np.array([1,1,0],dtype='i1'),'available':np.array([1,0,1],dtype=bool),'orders':np.array([1,0,0],dtype=bool),'pending':np.array([1,0,0],dtype='i1'),'position':np.array([0,1,0],dtype='i1'),'scheduled':np.ones(3,bool),'equity':np.ones(3),'trades':np.array([(0,self.t[0]+100,self.t[0]+600200,1,'timeout',0.,0)],dtype=dtype),'entry_price':np.array([100.]),'exit_price':np.array([100.])}
 def test_filters_and_local_row(self):
  self.assertEqual(inspect4b._indices('entry',self.t,self.a).tolist(),[0]);self.assertEqual(inspect4b._indices('blocked',self.t,self.a).tolist(),[1]);self.assertEqual(inspect4b._indices('abstention',self.t,self.a).tolist(),[2])
  row=inspect4b._row(self.k,self.E,self.pred,self.a,0,'entry',{0:0})
  self.assertEqual(row['decision']['reason'],'filled');self.assertEqual(row['execution']['exit_reason'],'timeout');self.assertEqual(len(row['inputs']['expert_standardized']),17);self.assertEqual(len(row['inputs']['gate_context']),21);self.assertAlmostEqual(sum(row['joint_mass'].values()),1.)
  self.assertEqual(inspect4b._row(self.k,self.E,self.pred,self.a,2,'all',{0:0})['decision']['reason'],'breakout_below_p20')
 def test_explicit_timestamp_ignores_default_entry_filter(self):
  self.assertEqual(inspect4b._select(self.t,self.a,'entry',int(self.t[1]),10).tolist(),[1])
  self.assertEqual(inspect4b._select(self.t,self.a,'entry',int(self.t[1])+1,10).tolist(),[])
  row=inspect4b._row(self.k,self.E,self.pred,self.a,1,'at',{0:0})
  self.assertIn('P_log_v',row['inputs']['gate_context']);self.assertIn('I_rev',row['inputs']['expert_standardized']);self.assertIn('D',row['inputs']['gate_context'])
 def test_aware_timestamp_required(self):
  self.assertEqual(inspect4b._ms('2023-01-01T00:00:00Z'),self.t[0])
  with self.assertRaises(Exception):inspect4b._ms('2023-01-01T00:00:00')
 def test_inspection_requires_real_guard(self):
  with self.assertRaises(RuntimeError):inspect4b._guard(SimpleNamespace(guard=lambda:False))
if __name__=='__main__':unittest.main()
