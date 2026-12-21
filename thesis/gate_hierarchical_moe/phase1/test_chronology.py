import unittest
from chronology import PURGE_NS, SECOND_NS, supervised_inside, timing

class Chronology(unittest.TestCase):
    def test_strict_boundary(self):
        boundary=2_000*SECOND_NS
        self.assertFalse(supervised_inside(boundary-PURGE_NS, boundary))
        self.assertTrue(supervised_inside(boundary-PURGE_NS-1, boundary))
    def test_horizon_and_exit(self):
        x=timing(0)
        self.assertEqual(x['anchor_ns'],100_000_000)
        self.assertEqual(x['label_horizon_end_ns'],600_100_000_000)
        self.assertEqual(x['possible_exit_ns'],600_200_000_000)
if __name__ == '__main__': unittest.main()
