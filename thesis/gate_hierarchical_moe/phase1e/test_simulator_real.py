"""Read-only real BTC midpoint checks and independent cash-ledger comparisons."""
import unittest
import numpy as np
from pathlib import Path
from simulator import replay
from test_simulator_reference import reference
P=Path('<HOME>/TradingUni/studies/gate_midpoint_05pct/cache/midpoint_100ms.dat')

class RealPath(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  x=np.memmap(P,dtype='float64',mode='r');start=300*864000
  z=np.asarray(x[start:start+200000]);valid=np.isfinite(z)&(z>0);bad=np.flatnonzero(~valid);edges=np.r_[-1,bad,len(z)];spans=np.diff(edges)-1;j=int(np.argmax(spans));assert spans[j]>=15000
  cls.p=z[edges[j]+1:edges[j]+15001].copy()
 def test_gap_accounting(self):
  p=self.p.copy();p[20:35]=np.nan;signals={0:(1.,.9)};r=replay(p,signals,.1);equity,trades=reference(p,signals,.1)
  self.assertEqual(r['trades'][0]['reason'],'gap');self.assertEqual(r['trades'][0]['exit_slot'],35);self.assertEqual(r['trades'][0]['unmarked_slots'],15);self.assertAlmostEqual(r['equity'],equity,places=10);self.assertEqual([(t['exit_slot'],t['reason']) for t in r['trades']],trades)
 def test_future_changes_do_not_change_prior_events(self):
  signals={0:(1.,.9),600:(1.,.1)};a=replay(self.p,signals,.1);p=self.p.copy();p[50:]*=1.1;b=replay(p,signals,.1)
  self.assertEqual([x for x in a['events'] if x[0]<50],[x for x in b['events'] if x[0]<50])
 def test_delay_and_manual_pnl(self):
  p=self.p.copy();p[20:25]=np.nan;r=replay(p,{0:(1.,.1)},.1);trade=r['trades'][0]
  self.assertEqual(trade['entry_slot'],1);self.assertEqual(trade['exit_slot'],25);self.assertAlmostEqual(r['equity'],1-(p[25]/p[1]-1),places=10)
if __name__=='__main__':unittest.main()
