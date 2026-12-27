import os,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from owned_storage_monitor import allocated
ROOT=Path(__file__).resolve().parents[1]
class OwnedStorageMonitorTest(unittest.TestCase):
 def test_counts_categories_and_deduplicates_hardlinks(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   p=Path(d);(p/'x.sqlite3').write_bytes(b'x'*100);(p/'x.sqlite3-wal').write_bytes(b'w'*100);(p/'events.jsonl').write_bytes(b'l'*100);os.link(p/'x.sqlite3',p/'same.sqlite3');(p/'foreign').symlink_to('/tmp')
   sizes,untracked=allocated(p);self.assertEqual(sizes['database_bytes'],(p/'x.sqlite3').stat().st_blocks*512);self.assertGreater(sizes['temporary_bytes'],0);self.assertGreater(sizes['logs_bytes'],0);self.assertEqual(untracked,1)
