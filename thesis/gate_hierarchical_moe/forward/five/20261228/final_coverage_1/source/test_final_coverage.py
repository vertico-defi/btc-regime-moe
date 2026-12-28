"""Synthetic final session and decision-coverage checks."""
import json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import final_coverage as c
class Tests(unittest.TestCase):
 def data(self):
  rows=[{'first_decision_utc':'1970-01-01T00:01:00+00:00'} for _ in range(18)];minutes=[{'t':60000,'finished_ms':60099,'on_time':True},{'t':120000,'finished_ms':120100,'on_time':False}];sessions=[{'t':1000,'pid':1,'event':'start'},{'t':120500,'pid':1,'event':'stop'}];events=[[60100,'F.42',json.dumps({'t':60100,'event':'gap_start'})],[60100,'F.43',json.dumps({'t':60100,'event':'gap_start'})]];return rows,minutes,sessions,events
 def test_late_gaps_and_clean_stop(self):
  rows,minutes,sessions,events=self.data();v=c.summarize(120000,rows,minutes,sessions,events,3);self.assertEqual((v['on_time_decisions'],v['late_or_unavailable_decisions']),(1,1));self.assertEqual((v['recorded_account_gap_events'],v['distinct_gap_event_times']),(2,1));self.assertEqual(v['final_session_stop_ms'],120500)
 def test_invalid_deadline_and_first_decision_rejected(self):
  rows,minutes,sessions,events=self.data();minutes[1]['on_time']=True
  with self.assertRaisesRegex(ValueError,'deadline'):c.summarize(120000,rows,minutes,sessions,events,3)
  rows,minutes,sessions,events=self.data();rows[0]['first_decision_utc']=None
  with self.assertRaisesRegex(ValueError,'timestamps differ'):c.summarize(120000,rows,minutes,sessions,events,3)
 def test_missing_final_stop_rejected_and_old_crash_disclosed(self):
  rows,minutes,sessions,events=self.data()
  with self.assertRaisesRegex(ValueError,'clean final session stop'):c.summarize(120000,rows,minutes,sessions[:-1],events,3)
  sessions.insert(0,{'t':100,'pid':2,'event':'start'});v=c.summarize(120000,rows,minutes,sessions,events,3);self.assertEqual(v['unmatched_starts'],1)
if __name__=='__main__':unittest.main()
