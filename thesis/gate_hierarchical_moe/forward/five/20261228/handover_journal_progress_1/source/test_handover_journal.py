"""Synthetic durable-intent and tamper checks; no service control."""
import json,sys,unittest,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from handover_decision import FACTS
from handover_journal import HandoverJournal,ROOT
class Tests(unittest.TestCase):
 def setUp(self):self.folder=ROOT/'tmp/synthetic'/('handover_journal_'+uuid.uuid4().hex);self.f={k:True for k in FACTS};self.f.update(legacy_inactive=False,successor_enrolled=False,final_checked=False,final_verified=False)
 def test_exclusive_lock_and_restart(self):
  j=HandoverJournal(self.folder,'synthetic');self.assertEqual(j.append(self.f)['action'],'persist_stop_intent')
  with self.assertRaises((BlockingIOError,OSError)):HandoverJournal(self.folder,'synthetic')
  j.close();k=HandoverJournal(self.folder,'synthetic');self.assertEqual((k.state,k.sequence),('stop_intent',1));k.close()
 def test_tamper_and_truncation_fail(self):
  j=HandoverJournal(self.folder,'synthetic');j.append(self.f);j.close();p=self.folder/'handover.jsonl';raw=p.read_bytes();p.write_bytes(raw[:-1])
  with self.assertRaises(ValueError):HandoverJournal(self.folder,'synthetic')
  row=json.loads(raw);row['after']='active';p.write_text(json.dumps(row)+'\n')
  with self.assertRaises(ValueError):HandoverJournal(self.folder,'synthetic')
if __name__=='__main__':unittest.main()
