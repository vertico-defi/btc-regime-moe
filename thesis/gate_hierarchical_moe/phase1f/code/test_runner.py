"""Synthetic integration checks. No external files, markets, or credentials."""
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
import engine as en
import replay_f
from verify import verify_account
from paired import decompose
from inputs_f import Prefix
import io

def example():
    lo=en.BOUNDS[1][0]
    t=np.arange(lo,lo+4*en.DAY,60000,dtype=np.int64)
    n=len(t)
    v=np.ones(n)
    d=dict(timestamp=t,T=v,Z=v,low=np.zeros(n,bool),D=np.ones(n,bool),
           raw=np.full((n,5),.56),calibrated=np.full((n,5),.76))
    b=dict(timestamp=t,raw=np.zeros(n),calibrated=np.zeros(n))
    b['raw'][10:14]=.24
    b['calibrated'][10:14]=.8
    b['calibrated'][20]=.4
    x=np.full(n*600,100.,float)
    x[10*600+2:10*600+4]=101.
    return lo,d,b,x

class Integrated(unittest.TestCase):
    def test_clock_prefix_and_pending_recovery(self):
        lo,d,b,x=example()
        keys=(1,42,'10','P2')
        args=(*keys,d,b,x,.2,None,lo,lo+4*en.DAY,en.BOUNDS[1][1])
        r,tr=en.make(*args,pilot=True)
        self.assertGreater(len(r['trades']),0)
        verify_account(r,tr,x,.2,None)
        self.assertFalse(tr['order'][12])
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            replay_f.resume_trial(p,keys,args,(r,tr),'key1')
            with self.assertRaises(AssertionError):
                en.read_path(p,keys,'different')
            with self.assertRaises(AssertionError):
                en.read_path(p,(1,42,'01','P2'),'key1')
        b['calibrated'][100:104]=.9
        d['raw'][101:,:]=.02
        x[100*600:]=99.
        r2,tr2=en.make(*args,pilot=True)
        for k in tr:
            np.testing.assert_array_equal(tr[k][:100],tr2[k][:100])

    def test_complete_real_pilot_code_on_synthetic_data(self):
        lo,d,b,x=example()
        with tempfile.TemporaryDirectory() as td:
            work=Path(td)
            E=work/'parent'
            (E/'data').mkdir(parents=True)
            np.savez(E/'data/fold1_direction.npz',**d)
            np.savez(E/'data/fold1_seed42_breakout.npz',**b)
            for c in en.OLD:
                for a in en.ARMS:
                    k=(1,42,c,a)
                    r,tr=en.make(*k,d,b,x,.2,None,lo,lo+4*en.DAY,lo+4*en.DAY)
                    r['mode']=en.OLD[c]
                    dest=en.original(E,*k)
                    en.save(dest,r,tr,'source')
            with patch('replay_f.year_grid',return_value=x), patch.dict(replay_f.BOUNDS,{1:(lo,lo+4*en.DAY)}):
                replay_f.pilot(work,E,None,None,{(1,42):.2},'fingerprint',lambda *a,**kw:None)
            result=en.get(work/'review/pilot_check.json')
            self.assertEqual(len(result['paths']),12)
            self.assertEqual(sum(r['old_prefix_matched'] for r in result['paths']),6)
            self.assertTrue(all(r['trades'] for r in result['paths']))

    def test_exact_factors_and_guard(self):
        lo,d,b,x=example()
        hi=lo+4*en.DAY
        for c in en.CELLS:
            for a in en.ARMS:
                t,B,p,g=en.select(d,b,c,a,hi)
                self.assertEqual(B[10],.24 if c[0]=='0' else .8)
                self.assertEqual(p[10],.56 if c[1]=='0' else .76)
        b['raw'][-1]=.9
        b['raw'][10:14]=0.
        r,tr=en.make(1,42,'00','P2',d,b,x,.2,None,lo,hi,hi)
        self.assertFalse(tr['order'].any())
        self.assertFalse(tr['scheduled'][-1])
        self.assertEqual(r['equity'],1.)
        self.assertTrue(np.isnan(en.measure(r,'00')['sharpe']))
        d['timestamp']=d['timestamp'].copy()
        d['timestamp'][2]+=60000
        with self.assertRaises(AssertionError):en.select(d,b,'00','P2',hi)

    def test_annual_guard_during_prefix(self):
        lo,d,b,x=example()
        hi=lo+en.DAY
        b['raw'][1439]=.8
        x[1439*600+2:1439*600+4]=101.
        r,tr=en.make(1,42,'00','P2',d,b,x[:864000],.2,None,lo,hi,en.BOUNDS[1][1],pilot=True)
        self.assertTrue(tr['order'][-1])
        verify_account(r,tr,x[:864000],.2,None)

    def test_effect_identity(self):
        y=np.random.default_rng(907).normal(size=(30,4,3,3))
        v=decompose(y,en.CELLS)
        np.testing.assert_allclose(v['B_mean']+v['D_mean'],v['total'])
        np.testing.assert_allclose(v['B0']+v['D0']+v['interaction'],v['total'])
        np.testing.assert_allclose(v['S10'][...,0],y[:,1,:,0]-y[:,1,:,1])

    def test_stops_before_following_year(self):
        raw=io.BytesIO(b'a,b\n1,2\n3,4\nNEVER READ')
        with io.BufferedReader(Prefix(raw,3)) as f: self.assertEqual(f.read(),b'a,b\n1,2\n3,4\n')
        self.assertEqual(raw.tell(),12)

