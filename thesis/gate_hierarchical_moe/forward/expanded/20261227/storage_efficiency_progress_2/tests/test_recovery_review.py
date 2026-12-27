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

class RealSyntheticCrashTest(unittest.TestCase):
 def test_abrupt_exit_restores_position_and_exits_on_first_valid_mark(self):
  import os,select,subprocess
  sys.path.insert(0,str(ROOT/'src'))
  from cohort_engine import CohortEngine
  from scoped_cohort_journal import ScopedCohortJournal
  from synthetic_crash_fixture import Models,quote
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   folder=Path(d)/'crash';p=subprocess.Popen([sys.executable,'-I','-B',str(ROOT/'src/synthetic_crash_fixture.py'),str(folder)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','NUMEXPR_NUM_THREADS':'1'})
   try:
    ready,_,_=select.select([p.stdout],[],[],60);self.assertTrue(ready,'synthetic child did not reach checkpoint');line=p.stdout.readline();self.assertEqual(json.loads(line)['status'],'synthetic_child_ready');p.kill();self.assertEqual(p.wait(timeout=10),-9)
    signature={'scope':'synthetic_crash_fixture'};reviewed=recovery_review.review_synthetic(folder,signature);self.assertEqual(reviewed['status'],'interrupted_journal_review_only');j=ScopedCohortJournal(folder,signature,'synthetic')
    try:
     e=CohortEngine(Models(),[0]*3,[1]*3,restored=j.restored_cohorts);t=e.last+500;j.start_session();action,events=e.tick(t,quote(t),lambda:t,allow_new=False);j.record_cohort(t,quote(t),action,events,e.snapshot(),True);j.end_session(True)
     self.assertEqual(e.cohorts['fixture']['accounts']['fixture'].position,0);self.assertEqual([x['event'] for x in events],['gap_start','exit']);self.assertEqual(events[-1]['reason'],'gap')
    finally:j.close()
    with self.assertRaisesRegex(ValueError,'not an interrupted'):recovery_review.review_synthetic(folder,signature)
   finally:
    if p.poll() is None:p.kill();p.wait(timeout=10)
    p.stdout.close();p.stderr.close()
