"""Synthetic clock gaps and invalid quotes cannot pass the aggregate audit."""
import sqlite3,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_standby_clock import inspect_clock

class Tests(unittest.TestCase):
 def setUp(self):
  self.db=sqlite3.connect(':memory:');self.addCleanup(self.db.close)
  self.db.execute('CREATE TABLE ticks(t INTEGER PRIMARY KEY,exchange_ms INTEGER,receive_ms INTEGER,book_id TEXT,bid TEXT,bid_size TEXT,ask TEXT,ask_size TEXT)')
  self.db.executemany('INSERT INTO ticks VALUES (?,?,?,?,?,?,?,?)',((t,t,t,'s','99','1','101','1') for t in range(0,1800001,100)))
 def test_complete_clock(self):self.assertEqual(inspect_clock(self.db)['clock_slots'],18001)
 def test_gap_and_invalid_quote_are_rejected(self):
  self.db.execute('DELETE FROM ticks WHERE t=100')
  with self.assertRaisesRegex(ValueError,'gaps or invalid'):inspect_clock(self.db)
  self.db.execute('INSERT INTO ticks VALUES (100,100,100,"s","99","1","101","1")')
  self.db.execute('UPDATE ticks SET receive_ms=t+1 WHERE t=200')
  with self.assertRaisesRegex(ValueError,'gaps or invalid'):inspect_clock(self.db)
  self.db.execute('UPDATE ticks SET receive_ms=t,ask_size="1e999" WHERE t=200')
  with self.assertRaisesRegex(ValueError,'gaps or invalid'):inspect_clock(self.db)

if __name__=='__main__':unittest.main()
