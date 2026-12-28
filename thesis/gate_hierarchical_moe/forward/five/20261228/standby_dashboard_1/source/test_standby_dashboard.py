"""Synthetic identity, staleness and non-enrollment dashboard checks."""
import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from standby_dashboard import render

class Tests(unittest.TestCase):
 def setUp(self):
  self.state={'status':'data_only_standby_running','worker_pid':10,'worker_start_ticks':50}
  self.ident={'pid':10,'ticks':50,'state':'S'}
  self.panel={'scope':'DATA-ONLY STANDBY','running':True,'writer_pid':10,'accounts':0,'last_slot_ms':10000,'ready':True,'accepted_messages':20,'reconnects':0,'missed':0,'risk':{'alerts':[]}}
 def test_status_is_clearly_data_only(self):
  result=render(self.state,self.panel,self.ident,10001);self.assertIn('NO ACCOUNTS ENROLLED',result);self.assertIn('warm ready',result)
 def test_stale_identity_and_accounts_fail_closed(self):
  for field,value in (('scope','PAPER ACTIVE'),('accounts',1),('writer_pid',11),('last_slot_ms',6000)):
   p=copy.deepcopy(self.panel);p[field]=value
   with self.assertRaises(ValueError):render(self.state,p,self.ident,10001)
  for field,value in (('ticks',51),('pid',11),('state','Z')):
   i=copy.deepcopy(self.ident);i[field]=value
   with self.assertRaises(ValueError):render(self.state,self.panel,i,10001)

if __name__=='__main__':unittest.main()
