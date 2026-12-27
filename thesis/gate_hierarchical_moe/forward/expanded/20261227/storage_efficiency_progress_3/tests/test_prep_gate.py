import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from prep_gate import PrepGate

class PrepGateTest(unittest.TestCase):
 def test_pause_resume_and_never_pause_after_go(self):
  g=PrepGate();self.assertEqual(g.update(['pressure'],False),['pause']);self.assertEqual(g.update([],True),[]);self.assertEqual(g.update([],True),[]);self.assertEqual(g.update([],True),['resume','go']);self.assertTrue(g.live);self.assertEqual(g.update(['pressure'],True),[])
 def test_invalid_telemetry_fails_closed(self):
  g=PrepGate();self.assertEqual(g.update(None,True),['pause']);self.assertFalse(g.live)

if __name__=='__main__':unittest.main()
