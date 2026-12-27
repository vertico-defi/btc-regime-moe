"""Synthetic checks for separate and conservative baseline accounting."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from storage_allowance import estimate,GIB
def rows(other=0,legacy=0):
 return [{'elapsed_seconds':i*30,'free_bytes':10**12-i*30*(other+legacy),'five_workspace_allocated_bytes':0,'legacy_journal_allocated_bytes':{'db':i*30*legacy}} for i in range(61)]
class Tests(unittest.TestCase):
 def test_zero_activity_retains_nonzero_floors(self):
  x=estimate(rows());self.assertEqual(x['unexplained_24h_allowance_bytes'],GIB);self.assertEqual(x['legacy_24h_allowance_bytes'],256*1024**2)
 def test_other_and_legacy_are_counted_separately(self):
  x=estimate(rows(other=20000,legacy=3000));self.assertEqual(x['unexplained_mean_bytes_per_second'],20000);self.assertEqual(x['legacy_mean_bytes_per_second'],3000);self.assertGreaterEqual(x['unexplained_24h_allowance_bytes'],2*20000*86400)
 def test_short_or_nonmonotone_rejected(self):
  with self.assertRaises(ValueError):estimate(rows()[:40])
  x=rows();x[10]['elapsed_seconds']=x[9]['elapsed_seconds']
  with self.assertRaises(ValueError):estimate(x)
if __name__=='__main__':unittest.main()
