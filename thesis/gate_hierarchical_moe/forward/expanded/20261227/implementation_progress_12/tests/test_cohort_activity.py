import json,sqlite3,sys,unittest,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from account import Account
from cohort_activity import summarize
from cohort_journal import account_id

class CohortActivityTest(unittest.TestCase):
 def test_counts_and_held_slots(self):
  account=Account();rows=[]
  for t,p,signal in [(0,'100',1),(100,'100',None),(200,'100.5',None),(300,'100.5',None)]:
   for e in account.step(t,p,signal):rows.append((account_id('c','p'),t,len(rows),zlib.compress(json.dumps(e).encode())))
  db=sqlite3.connect(':memory:');db.execute('CREATE TABLE events(account TEXT,t INTEGER,ordinal INTEGER,payload BLOB)');db.executemany('INSERT INTO events VALUES(?,?,?,?)',rows);s={'accounts':{account_id('c','p'):account.to_dict()},'cohort_index':{'c':{'t0':0}},'timestamp_ms':300};r=summarize(db,s)[account_id('c','p')];self.assertEqual(r['exposed_ms'],200);self.assertEqual(r['exposure_fraction'],.5);self.assertEqual(r['exit_reasons'],{'hit':1});self.assertEqual(r['entries'],1);db.close()
 def test_inconsistent_events_fail_closed(self):
  db=sqlite3.connect(':memory:');db.execute('CREATE TABLE events(account TEXT,t INTEGER,ordinal INTEGER,payload BLOB)');a=Account();a.position=1;s={'accounts':{account_id('c','p'):a.to_dict()},'cohort_index':{'c':{'t0':0}},'timestamp_ms':0}
  with self.assertRaises(ValueError):summarize(db,s)
  db.close()
