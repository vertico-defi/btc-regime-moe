import unittest
from phase2_run_paths import identity,year_grid,STOP
class RunPathTests(unittest.TestCase):
 def test_binding_fingerprint(self):
  s={'stream_sha256':'abc','lo':100,'hi':200,'guard_end':300,'cutoff':.15};a=identity('config',(1,42,'T'),s,True);self.assertEqual(a,identity('config',(1,42,'T'),s,True));self.assertNotEqual(a,identity('config',(1,42,'T'),s,False));self.assertNotEqual(a,identity('config',(1,42,'M'),s,True));b=dict(s,hi=201);self.assertNotEqual(a,identity('config',(1,42,'T'),b,True))
 def test_grid_refuses_reserved_time(self):
  with self.assertRaises(ValueError):year_grid(STOP-100,STOP+100)
if __name__=='__main__':unittest.main()
