import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from log_segments import read_segment,write_segment
ROOT=Path(__file__).resolve().parents[1]
class LogSegmentTest(unittest.TestCase):
 def test_exact_bytes_and_no_overwrite(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   folder=Path(d)/'logs';raw=b'line one\n\x00\xff\nlast';path=write_segment(folder,0,raw);self.assertEqual(read_segment(folder,0),raw)
   with self.assertRaises(FileExistsError):write_segment(folder,0,b'other')
   self.assertEqual(read_segment(folder,0),raw);value=bytearray(path.read_bytes());value[-1]^=1;path.write_bytes(value)
   with self.assertRaises(Exception):read_segment(folder,0)
 def test_outside_scope_is_rejected(self):
  with self.assertRaises(ValueError):write_segment('/tmp/not-an-expansion-fixture',0,b'x')
