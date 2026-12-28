"""Host integration test for an isolated transient synthetic service only."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from systemd_service_fixture import FixtureService
class Tests(unittest.TestCase):
 def test_transient_service_restart_and_stop(self):
  service=FixtureService()
  try:
   first=service.create();self.assertEqual(first['ActiveState'],'active');self.assertGreater(int(first['MainPID']),0)
   second=service.restart();self.assertEqual(second['ActiveState'],'active');self.assertGreater(int(second['MainPID']),0);self.assertNotEqual(first['MainPID'],second['MainPID'])
   service.stop();third=service.create();self.assertEqual(third['ActiveState'],'active');self.assertGreater(int(third['MainPID']),0)
  finally:
   if service.created:service.stop()
 def test_rejects_nonfixture_unit_without_control(self):
  service=FixtureService();service.created=True;service.unit='gate-moe-paper.service'
  with self.assertRaises(ValueError):service.inspect()
if __name__=='__main__':unittest.main()
