"""Synthetic aggregate checkpoint tests; never opens the legacy journal."""
import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from legacy_boundary_check import assess,ARMS,SEEDS
class Tests(unittest.TestCase):
 def setUp(self):self.sig={'schema':1,'mode':'PAPER','fees':0,'arms':list(ARMS),'seeds':list(SEEDS)};self.cp={'t':10000,'accounts':{f'{a}.{s}':{'position':0,'pending_side':0,'pending_reason':None,'halted':False,'last_ms':10000} for a in ARMS for s in SEEDS}}
 def test_flat_and_risks(self):
  self.assertTrue(assess(self.sig,self.cp,10000,10001)['flat_no_pending'])
  for field,value in [('position',1),('pending_side',-1),('pending_reason','exit'),('halted',True),('last_ms',9900)]:
   cp=copy.deepcopy(self.cp);next(iter(cp['accounts'].values()))[field]=value;self.assertFalse(assess(self.sig,cp,10000,10001)['flat_no_pending'])
  self.assertFalse(assess(self.sig,self.cp,10000,16000)['flat_no_pending'])
 def test_roster_and_clock_fail(self):
  cp=copy.deepcopy(self.cp);cp['accounts'].pop(next(iter(cp['accounts'])))
  with self.assertRaises(ValueError):assess(self.sig,cp,10000,10001)
  with self.assertRaises(ValueError):assess(self.sig,self.cp,9900,10001)
  for field,value in [('schema',True),('fees',False),('arms',list(ARMS)+['F']),('seeds',[42,43,44,42])]:
   sig=copy.deepcopy(self.sig);sig[field]=value
   with self.assertRaises(ValueError):assess(sig,self.cp,10000,10001)
if __name__=='__main__':unittest.main()
