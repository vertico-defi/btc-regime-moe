"""Small deterministic tests with no real forecasts, checkpoints or market data."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from x0_clock4a import Clock, Source, clock, exact, locate
from adoption_core import sha


class ClockChecks(unittest.TestCase):
    def setUp(self):
        gen = np.random.default_rng(42)
        self.t = np.arange(10,dtype='i8') * 60000
        self.x, self.h, self.z = [gen.normal(size=(10,m)) for m in (9,5,4)]
        self.p = 1/(1+np.exp(-self.z))
        self.f = Clock(self.t,self.x,self.h,self.z,self.p)
        self.w = np.full((10,4),.25)
        self.f.add_gates(self.w,self.w)
        self.idx = np.array([0,5,9])

    def test_selects_after_inference(self):
        i=self.idx
        out=self.f.rows(self.t[i],self.x[i],self.h[i])
        for k,r in [('P',self.p),('z',self.z),('A',self.w),('N',self.w)]:
            np.testing.assert_array_equal(out[k],r[i])

    def test_duplicate_unordered_unknown_and_reserved(self):
        for bad in ([0,0],[60000,0],[1],[1767225600000],[-60000],[]):
            with self.assertRaises(ValueError): locate(self.t,np.array(bad,dtype='i8'))
        with self.assertRaises(ValueError): clock(self.t.astype('f8'))
        with self.assertRaises(ValueError): locate(self.t,np.array([600000],dtype='i8'))

    def test_one_float_step_is_an_error(self):
        i=self.idx
        for k in (0,1):
            vals=[self.x[i],self.h[i]]
            vals[k][0,0]=np.nextafter(vals[k][0,0],np.inf)
            with self.assertRaises(ValueError): self.f.rows(self.t[i],*vals)
        with self.assertRaises(ValueError): exact(self.p,self.p.astype('f4'),'type')

    def test_weights_invalid(self):
        bad=self.w.copy()
        bad[3,1]=.9
        with self.assertRaises(ValueError): self.f.add_gates(self.w,bad)

    def test_routing_and_saved_forecast(self):
        i=self.idx
        ref=dict(timestamp=self.t,h=self.h,P=self.p,weight_A=self.w,weight_N=self.w)
        for a in ('F','A','N'):ref['p_'+a]=(self.w*self.p).sum(axis=1)
        e={k:v[i] for k,v in ref.items()}
        e['B']=np.array([.5,.9,.2])
        self.f.check_route(ref,e)
        out=dict(timestamp=e['timestamp'],B=e['B'],P_B0=e['P'],
                 w_X0_A=e['weight_A'],w_X0_N=e['weight_N'])
        for a in ('F','A','N'):out['p_X0_'+a]=e['p_'+a].copy()
        with tempfile.TemporaryDirectory() as name:
            obj=object.__new__(Source)
            obj.cell='fold1_seed42'
            path=Path(name)/'synthetic.npz'
            np.savez(path,**e)
            with patch.object(obj,'checked',return_value=path):
                obj.check_e(out)
                out['p_X0_N'][2]=np.nextafter(out['p_X0_N'][2],1.)
                with self.assertRaises(ValueError):obj.check_e(out)
        e['weight_N'][1,3]=.15
        with self.assertRaises(ValueError): self.f.check_route(ref,e)

    def test_calibration_and_reference_integrity(self):
        with tempfile.TemporaryDirectory() as name:
            obj=object.__new__(Source)
            obj.cell='fold2_seed44'
            obj.a=Path(name);obj.hashes={}
            (obj.a/'calibration').mkdir()
            cal={}
            for arm in ('F','A','N'):
                item={'slope':1.,'intercept':0.}
                rel='calibration/'+obj.cell+'_'+arm+'.json'
                (obj.a/rel).write_text(json.dumps({'calibration':item}))
                obj.hashes[rel]=sha(obj.a/rel)
                cal['X0',arm]=item
            obj.check_calibration(cal)
            cal['X0','A']['slope']=np.nextafter(1.,2.)
            with self.assertRaises(ValueError):obj.check_calibration(cal)
            (obj.a/rel).write_text('{}')
            with self.assertRaises(ValueError):obj.checked(rel)


if __name__=='__main__':unittest.main()
