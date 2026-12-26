import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import trade5b as d
DT=np.dtype([('index','i8'),('entry','i8'),('exit','i8'),('side','i1'),('reason','U7'),('ret','f8')])
def account(t,calls,idx):
 c=np.asarray(calls,dtype='i1'); ix=np.asarray(idx,dtype='i8')
 tr=np.array([(int(i),int(t[i]+100),int(t[i]+200),int(c[i]),'hit',.001) for i in ix],dtype=DT)
 return dict(available=np.ones(len(t),bool),calls=c,orders=c!=0,position=np.zeros(len(t),'i1'),pending=np.zeros(len(t),'i1'),scheduled=np.ones(len(t),bool),trades=tr)
class TradeMatching(unittest.TestCase):
 def test_reconciles_common_opposite_and_unique(self):
  t=np.arange(5,dtype='i8')*60000
  l=account(t,[1,1,1,0,0],[0,1,2]);r=account(t,[1,-1,0,1,0],[0,1,3])
  x=d.compare(t,l,r)
  self.assertEqual((x['common_same_side'],x['simultaneous_opposite'],x['left_only'],x['right_only']),(1,1,1,1))
  self.assertEqual(x['left_only_other_state']['other_abstained'],1)
  self.assertEqual(x['right_only_other_state']['other_abstained'],1)
  self.assertEqual(sum(x['assumed_flat_calls'].values()),len(t))
  s=d.summarize(t,l);self.assertEqual((s['fills'],s['submitted'],s['cancelled']),(3,3,0))
 def test_rejects_misaligned_trade_and_unreconciled_state(self):
  t=np.arange(3,dtype='i8')*60000;l=account(t,[1,0,0],[0]);r=account(t,[0,0,0],[])
  l['trades']['side'][0]=-1
  with self.assertRaises(ValueError):d.compare(t,l,r)
