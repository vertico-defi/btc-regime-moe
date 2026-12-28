"""Synthetic standby identity/freshness checks; no service control."""
import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from handover_preflight import standby_ok
class Tests(unittest.TestCase):
 def setUp(self):self.state={'status':'data_only_standby_running','worker_pid':10,'worker_start_ticks':50};self.panel={'scope':'DATA-ONLY STANDBY','writer_pid':10,'running':True,'ready':True,'accounts':0,'last_slot_ms':10000};self.ident={'pid':10,'ticks':50,'state':'S'}
 def test_valid(self):self.assertTrue(standby_ok(self.state,self.panel,self.ident,10001))
 def test_stale_mismatched_and_exposed_fail(self):
  for field,value in [('ready',False),('accounts',1),('accounts',False),('writer_pid',11),('last_slot_ms',6000),('scope','wrong')]:
   p=copy.deepcopy(self.panel);p[field]=value;self.assertFalse(standby_ok(self.state,p,self.ident,10001))
  for field,value in [('ticks',51),('state','Z'),('pid',11)]:
   i=copy.deepcopy(self.ident);i[field]=value;self.assertFalse(standby_ok(self.state,self.panel,i,10001))
if __name__=='__main__':unittest.main()
