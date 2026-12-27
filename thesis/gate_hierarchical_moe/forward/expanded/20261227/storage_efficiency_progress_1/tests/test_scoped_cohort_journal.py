import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from cohort_journal import CohortJournal
from scoped_cohort_journal import ScopedCohortJournal
ROOT=Path(__file__).resolve().parents[1]

class ScopedJournalTest(unittest.TestCase):
 def test_synthetic_schema_matches_cohort_journal(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   a=CohortJournal(Path(d)/'a',{'id':'same'},'synthetic');b=ScopedCohortJournal(Path(d)/'b',{'id':'same'},'synthetic')
   try:
    tables=('meta','ticks','decisions','events','sessions','daily_marks','cohort_plans')
    for table in tables:self.assertEqual(a.db.execute('PRAGMA table_info('+table+')').fetchall(),b.db.execute('PRAGMA table_info('+table+')').fetchall())
   finally:a.close();b.close()
 def test_production_scope_refuses_original_and_synthetic_paths(self):
  with self.assertRaises(ValueError):ScopedCohortJournal(ROOT.parent/'gate_moe_forward/paper_state',{},'production')
  with self.assertRaises(ValueError):ScopedCohortJournal(ROOT/'tmp/synthetic/not-a-production-cohort',{},'production')

if __name__=='__main__':unittest.main()
