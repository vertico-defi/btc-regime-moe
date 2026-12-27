"""Pure synthetic checks for pilot recovery evidence validation."""
import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify_pilot_recovery import sessions_check,assessment_check
class Tests(unittest.TestCase):
 def setUp(self):self.rows=[('a',1,None,100,2,200,1),('b',3,200,300,4,400,1)];self.doc={'status':'pass_pilot_data_reconstruction_only','session':'a','warmup_slots':18001,'longest_on_time_streak':3,'independent_scalar_oracle_policies':5,'first_next_slot_intents_checked':5}
 def test_restart_chain(self):self.assertEqual(sessions_check(self.rows,['a','b'])['restart_previous_checkpoint'],200)
 def test_bad_chain_fails(self):
  for row in [('b',3,199,300,4,400,1),('b',3,200,200,4,400,1),('b',1,200,300,4,400,1),('b',3,200,300,4,400,0)]:
   with self.assertRaises(ValueError):sessions_check([self.rows[0],row],['a','b'])
  with self.assertRaises(ValueError):sessions_check(self.rows,['a','a'])
 def test_assessment_checks(self):
  assessment_check(self.doc,'a')
  for key,val in [('status','pass_synthetic_data_reconstruction_only'),('warmup_slots',18000),('longest_on_time_streak',2),('independent_scalar_oracle_policies',4),('first_next_slot_intents_checked',4)]:
   d=copy.deepcopy(self.doc);d[key]=val
   with self.assertRaises(ValueError):assessment_check(d,'a')
if __name__=='__main__':unittest.main()
