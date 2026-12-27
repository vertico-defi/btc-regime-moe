"""Synthetic tests only; they never inspect or control active services."""
import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from handover_contract import blockers,ROSTER
class Contract(unittest.TestCase):
 def setUp(self):
  self.now=100.;self.e={'pilot':{'independently_verified':True},'publisher':{'dependency_resolved':True,'observed_at':100.},'legacy':{'running':True,'writer_verified':True,'observed_at':100.,'accounts':18,'all_flat':True,'pending_actions':0},'standby':{'data_only':True,'accounts':0,'warmup_slots':18001,'feed_valid':True,'observed_at':100.,'intended_roster':list(ROSTER)},'capacity':{'verified':True,'free_bytes':30*1024**3,'required_bytes':25*1024**3,'observed_at':100.},'rollback':{'isolated_test_passed':True,'service_configuration_preserved':True}}
 def test_all_synthetic_conditions(self):self.assertEqual(blockers(self.e,self.now),[])
 def test_missing_and_stale_fail_closed(self):
  for key in self.e:
   data=copy.deepcopy(self.e);del data[key];self.assertTrue(blockers(data,self.now))
  for key in ('publisher','legacy','standby','capacity'):
   data=copy.deepcopy(self.e);data[key]['observed_at']=94.;self.assertTrue(blockers(data,self.now))
 def test_safety_violations_fail(self):
  for key,field,value in [('publisher','dependency_resolved',False),('legacy','all_flat',False),('legacy','pending_actions',1),('legacy','accounts',17),('standby','data_only',False),('standby','warmup_slots',18000),('standby','accounts',1),('standby','intended_roster',['VOL']),('capacity','free_bytes',1),('capacity','required_bytes',1),('rollback','isolated_test_passed',False)]:
   data=copy.deepcopy(self.e);data[key][field]=value;self.assertTrue(blockers(data,self.now),(key,field))
  for key,field in [('legacy','pending_actions'),('legacy','accounts'),('standby','accounts'),('standby','warmup_slots')]:
   data=copy.deepcopy(self.e);data[key][field]=False;self.assertTrue(blockers(data,self.now),(key,field))
 def test_future_or_invalid_clock_fails(self):
  data=copy.deepcopy(self.e);data['legacy']['observed_at']=101.;self.assertTrue(blockers(data,self.now))
  with self.assertRaises(ValueError):blockers(self.e,float('nan'))
if __name__=='__main__':unittest.main()
