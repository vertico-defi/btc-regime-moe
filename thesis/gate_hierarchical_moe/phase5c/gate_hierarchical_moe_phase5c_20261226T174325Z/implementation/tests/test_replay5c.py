"""Small synthetic account tests only. No market data or actual receipts."""
import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from unittest.mock import patch
import numpy as np
from registry5c import Key
import replay5c as rb

LO = 1735689600000
END = 1767225600000
NEW = Key(3,42,'K6N')
DIAG = Key(3,42,'E1')

def never(*args,**kwargs):
    raise AssertionError('unexpected callback')

def fixture():
    # 3 calls, a blocked order during exposure, a cancelled order, one timeout.
    t = LO + np.array([0,1,11,12,10081],dtype=np.int64)*60000
    b = np.array([.2,.3,.2,.199,.9])
    p = np.array([.55,.45,.45,.97,.99])
    g = np.full(7*rb.DAY//100,100.)
    g[11*600+1] = np.nan
    out = dict(calls=np.array([1,-1,-1,0],dtype='i1'),
               scheduled=np.ones(4,bool), available=np.array([1,0,1,1],bool),
               orders=np.array([1,0,1,0],bool),pending=np.array([1,0,1,0],'i1'),
               equity=np.ones(4),position=np.array([0,1,0,0],'i1'),
               midnight=np.ones(8),midnight_quote=np.array([True]*7+[False]),
               trades=np.array([(0,LO+100,LO+600200,1,'timeout',0.,0)],dtype=rb.TRADE),
               entry_price=np.array([100.]),exit_price=np.array([100.]),
               extrema=np.array([1.,1.,1.,0.,2.]),daily=np.zeros(7))
    return t,b,p,g,out

class ReplayTests(unittest.TestCase):
    def setUp(self):
        tiny = patch.object(rb,'CLOCK_LENGTH',(5,5,5))
        tiny.start()
        self.addCleanup(tiny.stop)
        self.t,self.b,self.p,self.grid,self.out = fixture()

    def check(self):
        rb.validate(NEW,self.t,self.b,self.p,self.grid,never,self.out,pilot_days=7)

    def test_adapter_and_year_guard(self):
        def supplied(t,b,p,eligible,native,screen,lo,end,grid,exact,arm,**kw):
            self.assertEqual((len(t),lo,end,kw['guard_end']),(4,LO,LO+7*rb.DAY,END))
            self.assertEqual((screen,arm),('p20','F'))
            self.assertTrue(eligible.all())
            return self.out
        out = rb.replay(NEW,self.t,self.b,self.p,self.grid,never,supplied,pilot_days=7)
        rb.compare_recovery(out,self.out)
        with self.assertRaises(ValueError):
            rb.replay(NEW,self.t[:4],self.b,self.p,self.grid,never,never,pilot_days=7)
        with self.assertRaises(ValueError):
            rb.replay(DIAG,self.t,self.b,self.p,self.grid,never,never,pilot_days=7)

    def test_unsettled_pilot_propagates(self):
        def pending(*args,**kwargs):
            raise RuntimeError('unresolved_position_or_order')
        with self.assertRaisesRegex(RuntimeError,'unresolved_position_or_order'):
            rb.replay(NEW,self.t,self.b,self.p,self.grid,never,pending,pilot_days=7)

    def test_mutated_state_rejected(self):
        self.check()
        for field in ('calls','scheduled','available','orders','pending','equity',
                      'position','midnight','daily','extrema','midnight_quote'):
            with self.subTest(field=field):
                old = self.out[field].copy()
                self.out[field][0] = 0 if self.out[field][0] else 1
                with self.assertRaises(ValueError):
                    self.check()
                self.out[field] = old

    def test_exit_and_gap_rules(self):
        self.grid[6001] = 101.
        with self.assertRaisesRegex(ValueError,'first-hit'):
            self.check()
        self.out['trades']['reason'] = 'hit'
        self.out['extrema'][1] = 1.01
        self.out['extrema'][3] = 1.-1./1.01
        self.check()
        self.grid[3] = 101.
        with self.assertRaisesRegex(ValueError,'late exit'):
            self.check()
        self.grid[3] = 100.
        self.grid[6002] = np.nan
        self.out['trades']['reason'] = 'gap'
        self.out['trades']['gap_ms'] = 100
        self.out['trades']['exit'] += 100
        self.check()
        self.grid[6002] = 100.
        with self.assertRaisesRegex(ValueError,'gap recovery'):
            self.check()

    def test_prefix_quote_flag_and_recovery(self):
        parent = {k:v.copy() for k,v in self.out.items()}
        parent['midnight_quote'][-1] = True
        parent['daily'] = np.zeros(365)
        rb.compare_prefix(parent,self.out)
        parent['position'][1] = -1
        with self.assertRaisesRegex(ValueError,'prefix position'):
            rb.compare_prefix(parent,self.out)
        with self.assertRaises(ValueError):
            rb.compare_recovery(parent,self.out)

    def test_diagonal_is_never_an_annual_replay(self):
        bounded = np.broadcast_to(100.,((END-LO)//100,))
        with self.assertRaisesRegex(ValueError,'diagonal'):
            rb.replay(DIAG,self.t,self.b,self.p,bounded,never,never,parent=self.out)
        with self.assertRaises(ValueError):
            rb.verify_parent(NEW,self.t,self.b,self.p,bounded,never,self.out,{},{})

if __name__=='__main__':
    unittest.main()
