"""Small checks for distinctions that a complete-book snapshot cannot exercise."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compare import clocks, MIN, quality
from recorder_experiment import simulate


class EligibilityTests(unittest.TestCase):
    def setUp(self):
        self.t=31*MIN
        self.ep={t:(101.,("100","1","102","2"),1) for t in range(MIN,self.t+1,MIN)}

    def test_sizes_and_midpoint_have_different_support(self):
        self.ep[self.t-MIN]=(101.,None,1)
        price,common,_,_=clocks([self.t],self.ep)
        self.assertIn(self.t,price)
        self.assertNotIn(self.t,common)
        self.assertEqual(quality((1000,900,970,3,"100",None,"102","2")),(True,False))

    def test_old_size_is_unneeded(self):
        self.ep[MIN]=(101.,None,1)
        price,common,allbooks,_=clocks([self.t],self.ep)
        self.assertEqual(price,common)
        self.assertIn(self.t,common)
        self.assertNotIn(self.t,allbooks)

    def test_missing_endpoint_and_writer_boundary(self):
        self.ep[self.t]=(*self.ep[self.t][:2],2)
        self.assertIn(self.t,clocks([self.t],self.ep)[1])
        self.assertNotIn(self.t,clocks([self.t],self.ep,True)[1])
        del self.ep[MIN]
        self.assertNotIn(self.t,clocks([self.t],self.ep)[0])

    def test_future_and_expired_receipts(self):
        for ex,rx in [(100,3001),(2900,2899),(999,1100)]:
            self.assertEqual(quality((3000,ex,rx,1,100,1,101,2)),(False,False))

    def test_bounded_recorder_keeps_deadline_separate(self):
        _,_,complete,_,stats=simulate(8)
        _,_,small,_,drops=simulate(2)
        self.assertEqual(stats['late'],1)
        self.assertEqual(stats['overflow'],0)
        self.assertGreater(drops['overflow'],0)
        self.assertTrue(small<complete)


if __name__=="__main__":
    unittest.main()
