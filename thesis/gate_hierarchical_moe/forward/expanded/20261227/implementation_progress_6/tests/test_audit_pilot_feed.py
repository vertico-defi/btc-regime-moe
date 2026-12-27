import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from audit_pilot_feed import audit

def row(t,e=100,r=100,i='1',bid='100',bq='2',ask='102',aq='3'):return (t,e,r,i,bid,bq,ask,aq)
class AuditTest(unittest.TestCase):
 def test_reuse_and_streak(self):
  v=audit([row(100),row(200),row(300,e=250,r=250,i='2')],[],3);self.assertEqual(v['max_consecutive_valid_slots'],3);self.assertEqual(v['reused_slots'],1)
 def test_changed_duplicate_and_future_quote_are_rejected(self):
  with self.assertRaises(ValueError):audit([row(100),row(200,bq='4')],[],1)
  with self.assertRaises(ValueError):audit([row(100,e=101,r=101)],[],1)
 def test_id_reset_requires_recorded_reconnection(self):
  rows=[row(100,e=100,r=100,i='5'),row(200,e=200,r=200,i='1')]
  with self.assertRaises(ValueError):audit(rows,[],1)
  self.assertEqual(audit(rows,[150],2)['valid_slots'],2)
 def test_missing_slot_breaks_streak(self):
  rows=[row(100),(200,None,None,None,None,None,None,None),row(300,e=300,r=300,i='2')]
  with self.assertRaises(ValueError):audit(rows,[],2)

if __name__=='__main__':unittest.main()
