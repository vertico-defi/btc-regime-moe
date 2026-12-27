import json,sqlite3,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from matched_performance import daily_returns,paired,seed_dispersion,DAY

def ident(c,p):return json.dumps([c,p],separators=(',',':'))

class MatchedPerformanceTest(unittest.TestCase):
 def test_pairs_use_common_days_and_same_cohort(self):
  a,b='6A.P.p20.e42','6A.G.p20.e42';cohorts={'first':{'roster':[a,b]},'second':{'roster':[a]}}
  series={ident('first',a):{1:.1,2:.2},ident('first',b):{2:.05,3:.1},ident('second',a):{2:999}}
  rows=paired(series,cohorts);self.assertEqual(len(rows),1);r=rows[0];self.assertEqual(r['left']['days'],1);self.assertAlmostEqual(r['left']['gross_return'],.2);self.assertAlmostEqual(r['mean_daily_difference'],.15);self.assertEqual(r['unmatched_left_days'],1);self.assertEqual(r['unmatched_right_days'],1);self.assertIsNone(r['left']['sharpe']);self.assertTrue(r['left']['fewer_than_30_returns'])
 def test_empty_common_days_are_undefined(self):
  a,b='REFERENCE.N.e43','REFERENCE.A.e43';rows=paired({ident('x',a):{1:.1},ident('x',b):{2:.2}},{'x':{'roster':[a,b]}});self.assertEqual(rows[0]['left']['days'],0);self.assertIsNone(rows[0]['mean_daily_difference']);self.assertIsNone(rows[0]['left']['gross_return'])
 def test_seed_dispersion_stays_within_cohort(self):
  rows=[{'cohort':'a','comparison':'pair','seed':42,'left_policy':'l42','right_policy':'r42'},{'cohort':'a','comparison':'pair','seed':43,'left_policy':'l43','right_policy':'r43'},{'cohort':'b','comparison':'pair','seed':42,'left_policy':'l42','right_policy':'r42'}]
  series={ident('a','l42'):{1:.1,2:.9},ident('a','r42'):{1:0,2:0},ident('a','l43'):{1:.3},ident('a','r43'):{1:0},ident('b','l42'):{1:.9},ident('b','r42'):{1:0}}
  out=seed_dispersion(rows,series);self.assertEqual(len(out),2);self.assertAlmostEqual(out[0]['mean_of_seed_daily_differences'],.2);self.assertEqual(out[0]['common_days'],1);self.assertEqual(out[0]['seed_count'],2);self.assertIsNone(out[1]['sample_sd_of_seed_daily_differences'])
 def test_only_complete_valid_grid_and_adjacent_midnights(self):
  db=sqlite3.connect(':memory:');db.execute('CREATE TABLE ticks(t INTEGER,bid TEXT,ask TEXT)');db.execute('CREATE TABLE daily_marks(t INTEGER,account TEXT,equity REAL,quote_valid INTEGER)')
  db.executemany('INSERT INTO ticks VALUES(?,?,?)',[(0,'1','2'),(100,'1','2'),(DAY,'1','2'),(DAY+100,'1',None)])
  db.executemany('INSERT INTO daily_marks VALUES(?,?,?,?)',[(0,'a',100,1),(DAY,'a',110,1),(2*DAY,'a',121,1),(0,'b',100,1),(DAY,'b',110,0)])
  with patch('matched_performance.SLOTS',2):out=daily_returns(db)
  self.assertAlmostEqual(out['a'][0],.1);self.assertNotIn(1,out['a']);self.assertEqual(out['b'],{});db.close()
