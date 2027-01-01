import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from daily import denominators,DAY

class Availability(unittest.TestCase):
    def test_deadlines_include_outage(self):
        periods=denominators(26_700,3*DAY+60_100)
        self.assertEqual([x["scheduled"] for x in periods.values()],[1439,1440,1440,2])
        self.assertEqual([x["full"] for x in periods.values()],[False,True,True,False])
        self.assertTrue(all(x["timely"]==0 for x in periods.values()))
    def test_before_first_deadline(self):
        self.assertEqual(denominators(26_700,60_099),{})
        self.assertEqual(denominators(26_700,60_100)[0]["scheduled"],1)
    def test_midnight_and_exact_deadline(self):
        self.assertEqual(denominators(0,DAY)[0],dict(scheduled=1440,timely=0,admitted=0,full=True))
        self.assertEqual(denominators(0,DAY+100)[DAY]["scheduled"],1)

if __name__=="__main__":unittest.main()
