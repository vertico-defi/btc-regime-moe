"""Real Torch operations on entirely synthetic arrays. Mandatory on the target."""
import os
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
import torch
import feature_stage4a as fs
import training4a as tr
import forecasts4a as fc
from mixture4a import expert,gate
from x0_clock4a import Clock,gate_weights


class X0Wiring(unittest.TestCase):
    def test_full_before_mask_no_subset_inference(self):
        gen=np.random.default_rng(44)
        n=32771
        t=np.arange(n,dtype='i8')*60000
        x=gen.normal(size=(n,9))
        h=gen.normal(size=(n,5))
        nets=[expert(1,42,'E'+str(j),'X0') for j in range(1,5)]
        z=tr.logits(nets,x)
        p=torch.sigmoid(torch.from_numpy(z)).numpy()
        full=Clock(t,x,h,z,p)
        gates={('X0',a):gate(1,42,a,'X0') for a in ('A','N')}
        full.add_gates(*(gate_weights(gates['X0',a],h) for a in ('A','N')))
        m={'B_fit':np.array([1,4,125]),'B_validation':np.array([130,213]),
           'C':np.array([800,32767,32768,32770])}
        with tempfile.TemporaryDirectory(dir=tr.ROOT/'tmp') as tmp:
            root=Path(tmp)
            args=(1,42,'B0','X0',nets,{'t':t},m,{'X0':(x,h)},'fixture','scaler',full)
            with patch.object(tr,'ROOT',root),patch.object(fs,'ROOT',root),\
                 patch.object(tr,'bank_commits',return_value={'synthetic':True}),\
                 patch.object(tr,'logits',side_effect=AssertionError('subset inference')):
                for repeat in range(2):
                    bc,_=tr.seal_training_stream(*args)
                    for key,idx in m.items():
                        np.testing.assert_array_equal(bc['z_'+key],z[idx])
                        np.testing.assert_array_equal(bc['p_'+key],p[idx])
                full.z[1,0]=np.nextafter(full.z[1,0],np.inf)
                with self.assertRaises(ValueError):tr.seal_training_stream(*args)
        i=m['C']
        rows=full.rows(t[i],x[i],h[i])
        views={c:(gen.normal(size=(len(i),a)),gen.normal(size=(len(i),b))) for c,a,b in
               [('X1',17,13),('X2',17,21),('X3',25,21)]}
        views['X0']=(x[i],h[i])
        banks={'B0':nets}
        for c in ('X1','X3'):
            banks['B'+c[-1]]=[expert(1,42,'E'+str(j),c) for j in range(1,5)]
        for c in ('X1','X2','X3'):
            for arm in ('A','N'):gates[c,arm]=gate(1,42,arm,c)
        def non_x0(ns,x):
            if ns is nets:raise AssertionError('subset inference')
            return tr.logits(ns,x)
        with patch.object(fc,'logits',side_effect=non_x0):
            out=fc.routed(views,banks,gates,np.full(len(i),.5),x0=rows)
        for a in ('F','A','N'):
            w=np.full_like(rows['P'],.25) if a=='F' else rows[a]
            np.testing.assert_array_equal(out['X0',a]['p'],(w*p[i]).sum(1))
        self.assertIs(out['X1','F'],out['X2','F'])
