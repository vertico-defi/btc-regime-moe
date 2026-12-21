import unittest,numpy as np
from simulator import replay
class Test(unittest.TestCase):
 def test_hit_and_delay(self):
  p=np.full(7000,100.);p[2]=101;p[3:]=102
  r=replay(p,{0:(1,.9)},.5);self.assertEqual(r['trades'][0]['exit_slot'],3);self.assertAlmostEqual(r['equity'],1.02)
 def test_gap(self):
  p=np.full(7000,100.);p[2]=np.nan;p[3:]=99
  r=replay(p,{0:(1,.9)},.5);self.assertEqual(r['trades'][0]['reason'],'gap');self.assertAlmostEqual(r['equity'],.99)
 def test_timeout(self):
  p=np.full(7000,100.);r=replay(p,{0:(1,.9)},.5);self.assertEqual(r['trades'][0]['exit_slot'],6002)
if __name__=='__main__':unittest.main()

class IndependentAccounting(unittest.TestCase):
 def test_short_compounding_and_overshoot(self):
  p=np.full(14000,100.);p[2]=99.;p[3:]=98.;p[7002]=99.;p[7003:]=100.
  r=replay(p,{0:(1,.1),7000:(1,.1)},.5)
  self.assertAlmostEqual(r['equity'],1.02*(1-2/98));self.assertAlmostEqual(r['equity'],r['ledger_equity']);self.assertEqual(r['turnover'],4)
 def test_invalid_entry_cancel(self):
  p=np.full(7000,100.);p[1]=np.nan;r=replay(p,{0:(1,.9)},.5);self.assertEqual(r['equity'],1);self.assertEqual(r['events'][0][1],'cancel_entry')
 def test_gap_exit_delay(self):
  p=np.full(7000,100.);p[2]=101;p[3:6]=np.nan;p[6:]=102;r=replay(p,{0:(1,.9)},.5);self.assertEqual(r['trades'][0]['exit_slot'],6);self.assertEqual(r['trades'][0]['unmarked_slots'],3)

class CalendarChecks(unittest.TestCase):
 def test_day_boundary_midposition(self):
  p=np.full(900000,100.);p[863999]=100.1;p[864000]=100.2;p[864001:]=100.3
  r=replay(p,{863998:(1,.9)},.5,start_slot=0)
  self.assertAlmostEqual(r['utc_boundary_equity'][1],1+.1/100.1,places=10)
  self.assertTrue(r['utc_boundary_valid'][1])
 def test_missing_boundary_reported(self):
  p=np.full(900000,100.);p[864000]=np.nan;r=replay(p,{},.5)
  self.assertFalse(r['utc_boundary_valid'][1]);self.assertIn(1,r['missing_day_boundary_marks'])
 def test_flat_skip_speed(self):
  p=np.full(900000,100.);r=replay(p,{},.5);self.assertEqual(sum(r['occupancy_slots'].values()),len(p))

class EndBoundary(unittest.TestCase):
 def test_explicit_and_unavailable_end(self):
  p=np.full(864000,100.);a=replay(p,{},.5,end_boundary_price=100.)
  self.assertTrue(a['utc_boundary_valid'][1]);self.assertEqual(a['utc_boundary_equity'][1],1.)
  b=replay(p,{},.5);self.assertFalse(b['utc_boundary_valid'][1]);self.assertIsNone(b['sharpe'])

class ExactBarriers(unittest.TestCase):
 def test_equal_lower_is_hit(self):
  p=np.full(7000,10017.);p[2]=9966.915;p[3:]=9966.915
  r=replay(p,{0:(1.,.9)},.5);self.assertEqual(r['reason'],'ambiguous_float64_barrier_requires_source_decimal')
 def test_equal_upper_is_hit(self):
  p=np.full(7000,10017.);p[2]=10067.085;p[3:]=10067.085
  r=replay(p,{0:(1.,.9)},.5);self.assertEqual(r['reason'],'ambiguous_float64_barrier_requires_source_decimal')

class DecimalCallback(unittest.TestCase):
 def test_exact_equal_and_clock(self):
  p=np.full(7000,10017.);p[2]=9966.915;p[3:]=9966.915;calls=[]
  def cb(a,b):calls.append((a,b));return -1
  r=replay(p,{0:(1.,.9)},.5,decimal_direction=cb)
  self.assertEqual(calls,[(1625097600100,1625097600200)]);self.assertEqual(r['trades'][0]['exit_slot'],3)
 def test_exact_no_hit_then_gap(self):
  p=np.full(7000,10017.);p[2]=9966.915;p[3]=np.nan;p[4:]=10017.
  r=replay(p,{0:(1.,.9)},.5,decimal_direction=lambda a,b:0)
  self.assertEqual(r['trades'][0]['reason'],'gap');self.assertEqual(r['trades'][0]['exit_slot'],4)
 def test_failed_lookup_withheld(self):
  p=np.full(7000,10017.);p[2]=9966.915
  def fail(a,b):raise ValueError('missing source')
  r=replay(p,{0:(1.,.9)},.5,decimal_direction=fail);self.assertEqual(r['reason'],'source_decimal_lookup_failed')
