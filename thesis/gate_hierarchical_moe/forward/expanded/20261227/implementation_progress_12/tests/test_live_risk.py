import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from live_risk import LiveRisk

class LiveRiskTest(unittest.TestCase):
 def test_three_healthy_samples_and_legacy_regression(self):
  r=LiveRisk();ok={'alerts':[],'warnings':[]}
  self.assertFalse(r.update(0,ok,(1,1))['allow_new'])
  self.assertFalse(r.update(2,ok,(1,1))['allow_new'])
  self.assertTrue(r.update(4,ok,(1,1))['allow_new'])
  v=r.update(6,ok,(2,1));self.assertFalse(v['allow_new']);self.assertIn('legacy_operational_counter_changed',v['alerts'])
  self.assertFalse(r.update(8,ok,(2,1))['allow_new'])
  self.assertFalse(r.update(10,ok,(2,1))['allow_new'])
  self.assertTrue(r.update(12,ok,(2,1))['allow_new'])
 def test_sustained_pressure_causes_sticky_drain(self):
  r=LiveRisk(sustained_seconds=4);bad={'alerts':['memory_headroom'],'warnings':[]}
  self.assertFalse(r.update(0,bad,(0,0))['draining'])
  self.assertTrue(r.update(4,bad,(0,0))['draining'])
  for i in range(3):v=r.update(6+i*2,{'alerts':[],'warnings':[]},(0,0))
  self.assertTrue(v['draining']);self.assertFalse(v['allow_new'])
 def test_missing_telemetry_and_invalid_counters_fail_closed(self):
  r=LiveRisk();self.assertFalse(r.update(0,{'alerts':[],'warnings':['swap']},(0,0))['allow_new'])
  with self.assertRaises(ValueError):r.update(2,{'alerts':[]},(-1,0))

if __name__=='__main__':unittest.main()
