import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from journal import Journal
from account import Account
ROOT=Path(__file__).resolve().parents[1]
class Journaling(unittest.TestCase):
 def setUp(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True);self.temp=tempfile.TemporaryDirectory(dir=base);self.path=Path(self.temp.name)
 def tearDown(self):self.temp.cleanup()
 def test_recovery_rollback_and_single_writer(self):
  j=Journal(self.path,{'roster':['a']},'synthetic');j.record(100,None,None,[],{'timestamp_ms':100},True)
  with self.assertRaises(BlockingIOError):Journal(self.path,{'roster':['a']},'synthetic')
  j.record(200,None,None,[],{'timestamp_ms':200});j.close();k=Journal(self.path,{'roster':['a']},'synthetic');self.assertEqual(k.restored['timestamp_ms'],100);k.record(300,None,None,[],{'timestamp_ms':300},True);k.close()
  with self.assertRaises(ValueError):Journal(self.path,{'roster':['different']},'synthetic')
 def test_production_and_other_paths_rejected(self):
  with self.assertRaises(ValueError):Journal(self.path,{},'production')
  with self.assertRaises(ValueError):Journal(ROOT.parent/'gate_moe_forward/paper_state',{},'synthetic')
 def test_unique_event_identity(self):
  j=Journal(self.path,{},'synthetic');j.record(100,None,None,[{'account':'a','event':'signal'},{'account':'a','event':'entry'}],{'timestamp_ms':100},True);self.assertEqual(j.db.execute('SELECT count(*) FROM events').fetchone()[0],2);j.close()
 def test_book_id_above_signed_sqlite_range_is_lossless(self):
  j=Journal(self.path,{},'synthetic');q={'id':2**64+1};j.record(100,q,None,[],{'timestamp_ms':100},True);self.assertEqual(j.db.execute('SELECT book_id FROM ticks').fetchone()[0],str(2**64+1));j.close()
 def test_midnight_marks_record_missing_quote_without_fabricated_exposed_equity(self):
  a=Account();b=Account();a.step(86399900,'101',1);a.step(86400000,'101');b.step(86400000,'101');j=Journal(self.path,{},'synthetic');q={'bid':'100','ask':'102','bid_size':'1','ask_size':'1','exchange_ms':86400000,'receive_ms':86400000,'id':1};state={'timestamp_ms':86400000,'accounts':{'a':a.to_dict(),'b':b.to_dict()}};j.record(86400000,q,None,[],state,True)
  a.step(172800000,None);b.step(172800000,None);state={'timestamp_ms':172800000,'accounts':{'a':a.to_dict(),'b':b.to_dict()}};j.record(172800000,None,None,[],state,True)
  rows=j.db.execute('SELECT t,account,equity,quote_valid FROM daily_marks ORDER BY t,account').fetchall();self.assertEqual(rows[0][2:],(10000.0,1));self.assertEqual(rows[2][2:],(None,0));self.assertEqual(rows[3][2:],(10000.0,0));j.close()
