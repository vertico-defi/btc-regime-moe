import json,sqlite3,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import recovery_review
ROOT=Path(__file__).resolve().parents[1]
class FakeJournal:
 def __init__(self,*args):
  self.db=sqlite3.connect(':memory:');self.db.execute('CREATE TABLE sessions(id TEXT,first_slot INTEGER,clean INTEGER)');self.db.execute('INSERT INTO sessions VALUES (?,?,?)',('s',100,None));self.last=200;self.restored_cohorts={'cohorts':{},'pending':{}}
 def close(self):self.db.close()
class RecoveryReviewTest(unittest.TestCase):
 def test_interrupted_journal_review_and_pressure_rejection(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   root=Path(d);folder=root/'runtime/c';folder.mkdir(parents=True);(folder/'paper.sqlite3').touch();panel={'scope':'PRODUCTION PAPER','last_slot_ms':200,'faulted':False,'risk':{'draining':False,'alerts':[]}};(folder/'panel.json').write_text(json.dumps(panel))
   with patch.object(recovery_review,'ROOT',root),patch.object(recovery_review,'ScopedCohortJournal',FakeJournal):
    self.assertEqual(recovery_review.review(folder,{})['status'],'interrupted_journal_review_only');panel['risk']['alerts']=['memory_pressure'];(folder/'panel.json').write_text(json.dumps(panel))
    with self.assertRaisesRegex(ValueError,'pressure'):recovery_review.review(folder,{})
 def test_foreign_folder_rejected(self):
  with self.assertRaises(ValueError):recovery_review.review('/tmp/foreign',{})
