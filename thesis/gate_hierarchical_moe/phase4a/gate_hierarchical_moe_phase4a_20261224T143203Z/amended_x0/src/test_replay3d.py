"""Small synthetic fixtures for the 3D label constructor and replay adapter."""
import unittest
import numpy as np
import replay3d as r


def case(times=(0,),days=1):
    return dict(t=np.array(times,dtype='i8'),lo=0,end=r.DAY*days), np.full(864000*days,100.)


def labels(c,g,exact=None,need=None,end=None):
    if need is None:
        need = np.ones(len(c['t']),bool)
    return r.hypothetical(c,g,exact,0,end or c['end'],need)


def account(c,g,calls,exact=None):
    return r.account(c,g,exact,0,c['end'],np.array(calls,'i1'))


class Hypothetical(unittest.TestCase):
    def test_exact_and_overshoot(self):
        c,g = case()
        g[2:5] = [100.5,100.5,100.82]
        looked = []
        def exact(x,y):
            looked.append((x,y))
            return int(y==300)
        h = labels(c,g,exact)
        self.assertEqual(looked,[(100,200),(100,300)]*2)
        self.assertEqual(h['first_hit'][0],1)
        self.assertEqual(h['exit_ms'][0],400)
        self.assertAlmostEqual(h['ret_long'][0],.0082)
        self.assertTrue(h['checked'].all())
        with self.assertRaises(ValueError):
            labels(c,g)
        with self.assertRaises(ValueError):
            labels(c,g,lambda x,y:2)

    def test_cancel_and_censor(self):
        c,g = case((0,60000,120000))
        g[1] = np.nan
        g[602:607] = np.nan
        g[607] = 100.1
        g[1202] = 99
        g[1203:1205] = np.nan
        g[1205] = 100.4
        h = labels(c,g)
        self.assertEqual(h['reason'].tolist(),['cancel','gap','gap'])
        self.assertEqual(h['first_hit'].tolist(),[-2,-2,-1])
        self.assertEqual(h['gap_ms'].tolist(),[0,500,200])
        self.assertEqual(h['settled_ms'].tolist(),[100,60700,120500])
        self.assertEqual(h['entry_ms'].tolist(),[-1,60100,120100])
        np.testing.assert_allclose(h['ret_long'],[0,.001,.004])
        a = account(c,g,[1,1,-1])
        self.assertEqual(r.verify_orders(c,a,h),3)
        self.assertEqual(a['orders'].sum(),3)
        self.assertEqual(len(a['trades']),2)
        self.assertAlmostEqual(a['terminal'],1.001*.996)
        h['ret_long'][2] = 0
        with self.assertRaises(ValueError):
            r.verify_orders(c,a,h)

    def test_final_tick_wins_and_exit_gap(self):
        c,g = case()
        g[6001:6003] = [99.3,99.1]
        h = labels(c,g)
        self.assertEqual(h['first_hit'][0],-1)
        self.assertEqual(h['reason'][0],'hit')
        self.assertEqual(h['exit_ms'][0],600200)
        self.assertAlmostEqual(h['ret_long'][0],-.009)
        g[6001:6003] = [100.2,np.nan]
        h = labels(c,g)
        self.assertEqual(h['first_hit'][0],0)
        self.assertEqual(h['reason'][0],'gap')
        self.assertEqual(h['gap_ms'][0],100)
        self.assertEqual(h['exit_ms'][0],600300)

    def test_strict_settlement_and_no_later_read(self):
        c,g = case()
        g[100:6020] = np.nan
        calls = []
        def read(lo,hi):
            calls.append((lo,hi))
            self.assertLessEqual(hi,602000)
            return g[lo//100:hi//100]
        h = labels(c,read,end=602000)
        self.assertEqual(h['reason'][0],'unsettled')
        self.assertEqual(h['settled_ms'][0],-1)
        self.assertTrue(np.isnan(h['ret_long'][0]))
        with self.assertRaises(RuntimeError):
            r.scan(c,h,np.array([1]))
        with self.assertRaises(ValueError):
            labels(c,read,end=600200)
        with self.assertRaises(ValueError):
            labels(c,read,end=r.STOP+100)
        self.assertEqual(calls,[(0,602000)])
        h = labels(c,g[:6021],end=602100)
        self.assertEqual(h['settled_ms'][0],602000)

    def test_unsettled_rejects_and_sparse_masks(self):
        c,g = case((0,60000))
        g[610:] = np.nan
        h = labels(c,g,need=np.array([True,False]))
        self.assertEqual(h['reason'].tolist(),['unsettled','skip'])
        self.assertEqual(h['checked'].tolist(),[True,False])
        with self.assertRaises(RuntimeError):
            account(c,g,[1,0])
        with self.assertRaises(ValueError):
            labels(c,g,need=np.ones(1,bool))

    def test_resample_detects_corruption(self):
        c,g = case((0,60000))
        h = labels(c,g)
        h['settled_ms'][0] += 100
        with self.assertRaises(ValueError):
            r.verify_sample(c,g,None,0,c['end'],np.ones(2,bool),h)


class Portfolios(unittest.TestCase):
    def test_overlap_timeout_and_ledger(self):
        c,g = case((0,60000,600000,660000))
        g[100] = 100.4
        g[200] = 99.6
        g[6002] = 100.1
        g[12602] = 100.2
        h = labels(c,g)
        self.assertEqual(h['reason'].tolist(),['timeout']*4)
        self.assertEqual(h['entry_ms'].tolist(),[100,60100,600100,660100])
        a = account(c,g,[1,-1,1,-1])
        self.assertEqual(a['orders'].tolist(),[True,False,False,True])
        self.assertEqual(a['position'].tolist(),[0,1,1,0])
        self.assertEqual(a['trades']['side'].tolist(),[1,-1])
        self.assertAlmostEqual(a['daily'][0],1.001*.998-1)
        self.assertAlmostEqual(a['extrema'][3],1-.996/1.004)
        self.assertEqual(a['extrema'][4],4)
        self.assertEqual(r.verify_orders(c,a,h),2)

    def test_same_tick_and_reversal(self):
        c,g = case((0,60000,120000))
        g[599] = 100.8
        g[600] = 100.1
        h = labels(c,g)
        a = account(c,g,[1,-1,-1])
        self.assertEqual(a['orders'].tolist(),[True,False,True])
        self.assertEqual(a['available'].tolist(),[True,False,True])
        self.assertEqual(a['position'].tolist(),[0,0,0])
        self.assertEqual(r.verify_orders(c,a,h),2)

    def test_fewer_approvals_more_fills(self):
        c,g = case((0,60000,120000))
        g[601:603] = [100.4,99.8]
        h = labels(c,g)
        for calls,n in [([1,1,1],1),([0,1,1],2),([0,0,0],0)]:
            a = account(c,g,calls)
            self.assertEqual(r.verify_orders(c,a,h),n)
            self.assertEqual(len(a['trades']),n)

    def test_causal_future_perturbation(self):
        c,g = case((0,60000,120000,180000))
        a = account(c,g,[1,-1,-1,1])
        g[601:605] = [99.,98.5,99.2,100.]
        b = account(c,g,[1,-1,1,-1])
        for k in ('orders','available','position','equity'):
            np.testing.assert_array_equal(a[k][:2],b[k][:2])
        self.assertNotEqual(a['trades']['exit'][0],b['trades']['exit'][0])

    def test_midnight_and_held_gap(self):
        c,g = case((r.DAY-60000,),2)
        g[864000] = 100.4
        a = account(c,g,[1])
        np.testing.assert_allclose(a['daily'],[.004,1/1.004-1])
        g[864000] = np.nan
        with self.assertRaisesRegex(ValueError,'missing held mark'):
            account(c,g,[1])
        a = account(c,g,[0])
        np.testing.assert_array_equal(a['daily'],[0.,0.])
        self.assertEqual(a['midnight_quote'].tolist(),[True,False,False])

    def test_pilot_no_liquidation(self):
        c,g = case((r.DAY-60000,),2)
        with self.assertRaisesRegex(RuntimeError,'unresolved_position_or_order'):
            r.account(c,g[:864000],None,0,r.DAY,np.array([1]),guard_end=2*r.DAY)
        with self.assertRaisesRegex(ValueError,'outside calendar'):
            r.account(c,g[:864000],None,0,r.DAY,np.array([1]))
        a = account(c,g,[1])
        self.assertEqual(a['trades']['exit'][0],r.DAY+540200)

    def test_bad_clock_sign_and_arm(self):
        c,g = case((0,0))
        with self.assertRaises(ValueError):
            account(c,g,[1,0])
        c,g = case()
        with self.assertRaises(ValueError):
            account(c,g,[2])
        c['ps'] = {'N':np.array([.45])}
        with self.assertRaisesRegex(ValueError,'call direction'):
            r.account(c,g,None,0,r.DAY,np.array([1]),arm='N')
        with self.assertRaisesRegex(ValueError,'require an arm'):
            account(c,g,[0])


if __name__ == '__main__':
    unittest.main()
