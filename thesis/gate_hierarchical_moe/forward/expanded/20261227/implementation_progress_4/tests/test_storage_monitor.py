import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from storage_monitor import RESERVE,project

class StorageTest(unittest.TestCase):
 def test_24_hour_margin_and_larger_horizons_use_measured_growth(self):
  rows=[{'wall_ms':0,'free_bytes':RESERVE+10*1024**3,'pilot_database_bytes':0},{'wall_ms':1800000,'free_bytes':RESERVE+10*1024**3-100*1024**2,'pilot_database_bytes':100*1024**2}]
  out=project(rows,1024**2);self.assertTrue(out['measurement_sufficient']);self.assertTrue(out['margin_24h']);self.assertGreater(out['additional_bytes_90_days'],out['additional_bytes_30_days'])
 def test_no_growth_or_insufficient_duration_never_certifies_margin(self):
  a={'wall_ms':0,'free_bytes':RESERVE+1024**3,'pilot_database_bytes':0};b={**a,'wall_ms':1800000};out=project([a,b],0);self.assertFalse(out['margin_24h']);self.assertIsNone(out['additional_bytes_30_days'])
  b={**b,'wall_ms':60000,'pilot_database_bytes':100};self.assertFalse(project([a,b],0)['measurement_sufficient'])

if __name__=='__main__':unittest.main()
