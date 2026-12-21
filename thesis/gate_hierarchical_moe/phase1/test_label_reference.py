import math, unittest
from label_reference import first_hit

class FirstHit(unittest.TestCase):
    def test_expiry_counts(self):
        s=[100.0]*6002; s[-1]=101; self.assertEqual(first_hit(s)['hit_slot'],6001)
    def test_hit_before_gap_retained(self):
        s=[100.0]*6002; s[2]=101; s[3]=math.nan; self.assertEqual(first_hit(s)['outcome'],'UP')
    def test_gap_censors(self):
        s=[100.0]*6002; s[20]=math.nan; s[21]=101; self.assertIsNone(first_hit(s)['outcome'])
    def test_missing_anchor(self):
        self.assertEqual(first_hit([100.0,math.nan])['censor_reason'],'anchor_unavailable')
    def test_complete_no_hit(self):
        self.assertEqual(first_hit([100.0]*6002)['outcome'],'NEITHER')
    def test_first_wins(self):
        s=[100.0]*6002; s[4]=99; s[5]=101; self.assertEqual(first_hit(s)['outcome'],'DOWN')
if __name__ == '__main__': unittest.main()
