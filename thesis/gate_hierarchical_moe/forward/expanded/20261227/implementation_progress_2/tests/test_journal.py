import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from journal import Journal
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
