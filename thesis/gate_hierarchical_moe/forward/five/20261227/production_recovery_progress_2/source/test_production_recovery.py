"""Synthetic clock/filter reconstruction tests; no live data or service."""
import json,sqlite3,sys,types,unittest,zlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import production_recovery as r
from regime import Filter
class Tests(unittest.TestCase):
 def setUp(self):
  self.db=sqlite3.connect(':memory:');self.db.execute('CREATE TABLE ticks(t INTEGER,exchange_ms INTEGER,receive_ms INTEGER,book_id TEXT,bid TEXT,bid_size TEXT,ask TEXT,ask_size TEXT)');self.db.execute('CREATE TABLE decisions(t INTEGER,payload BLOB)');self.n=r.WARM+1000;self.t=(self.n-1)*100
  self.db.executemany('INSERT INTO ticks VALUES(?,?,?,?,?,?,?,?)',((i*100,i*100,i*100,str(i),'99','1','101','1') for i in range(self.n)));t=(self.t//60000)*60000;self.db.execute('INSERT INTO decisions VALUES(?,?)',(t,zlib.compress(json.dumps({'timestamp_ms':t,'state':[1/6]*6}).encode())));self.db.commit();self.j=types.SimpleNamespace(db=self.db,last=self.t,session_id=None);self.params=(np.full(6,1/6),np.full((6,6),1/6),np.zeros((6,2)),np.ones((6,2)),np.zeros(2),np.ones(2));self.hmm=Filter(*self.params);self.engine=types.SimpleNamespace(last=self.t,models=types.SimpleNamespace(hmm=self.hmm),clock=None)
 def tearDown(self):self.db.close()
 def test_clock_and_filter_restored(self):
  reference=r.Clock([0,0,0],[1,1,1])
  for i in range(self.n):
   t=i*100;reference.tick(t,{'exchange_ms':t,'receive_ms':t,'id':str(i),'bid':'99','bid_size':'1','ask':'101','ask_size':'1','mid':'100'})
  result=r.restore(self.engine,self.j,[0,0,0],[1,1,1]);self.assertEqual(result['clock_rows'],r.WARM+600);self.assertEqual(self.engine.clock.last,self.t);self.assertEqual(self.hmm.t,(self.t//60000)*60000);np.testing.assert_array_equal(self.hmm.q,np.full(6,1/6));self.assertEqual(len(self.engine.clock.minutes),31);self.assertEqual(self.engine.clock.streak,r.WARM)
  end=(self.t//60000+1)*60000
  for t in range(self.t+100,end+100,100):
   q={'exchange_ms':t,'receive_ms':t,'id':'next','bid':'99','bid_size':'1','ask':'101','ask_size':'1','mid':'100'};a=reference.tick(t,q);b=self.engine.clock.tick(t,q)
  self.assertIsNotNone(a);self.assertIsNotNone(b)
  for key in ('X0','price_extra','L1','signals','hmm_emission'):np.testing.assert_array_equal(a[key],b[key])
  self.assertEqual(a['original'],b['original'])
  uninterrupted=Filter(*self.params);uninterrupted.t=(self.t//60000)*60000;uninterrupted.q=np.full(6,1/6);expected,expected_reset=uninterrupted.update(end,a['hmm_emission']);actual,actual_reset=self.hmm.update(end,b['hmm_emission']);np.testing.assert_array_equal(expected,actual);self.assertEqual(expected_reset,actual_reset)
 def test_incomplete_quote_rejected(self):
  self.db.execute('UPDATE ticks SET ask=NULL WHERE t=?',(self.t,));self.db.commit()
  with self.assertRaises(ValueError):r.restore(self.engine,self.j,[0,0,0],[1,1,1])
 def test_restart_gap_resets_clock_and_future_filter(self):
  r.restore(self.engine,self.j,[0,0,0],[1,1,1]);t=self.t+200;q={'exchange_ms':t,'receive_ms':t,'id':'gap','bid':'99','bid_size':'1','ask':'101','ask_size':'1','mid':'100'}
  self.assertIsNone(self.engine.clock.tick(t,q));self.assertEqual(self.engine.clock.streak,1);self.assertEqual(len(self.engine.clock.minutes),0)
  _,reset=self.hmm.update((self.t//60000+31)*60000,[0.,0.]);self.assertTrue(reset)
 def test_invalid_filter_and_busy_journal_rejected(self):
  self.db.execute('UPDATE decisions SET payload=?',(zlib.compress(json.dumps({'timestamp_ms':self.hmm.t,'state':[2]*6}).encode()),));self.db.commit()
  with self.assertRaises(ValueError):r.restore(self.engine,self.j,[0,0,0],[1,1,1])
  self.j.session_id='busy'
  with self.assertRaises(ValueError):r.restore(self.engine,self.j,[0,0,0],[1,1,1])
if __name__=='__main__':unittest.main()
