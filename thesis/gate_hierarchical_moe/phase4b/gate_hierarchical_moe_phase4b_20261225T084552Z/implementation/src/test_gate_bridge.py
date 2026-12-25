"""Small in-memory gate tests. A skipped Torch test is never production evidence."""
import io
import unittest
from importlib.util import find_spec

import numpy as np
from cross_keys import Key
import gate_bridge as gb

K = Key(1, 42, 43, 'X1', 'N')
D = dict(design_sha256='1'*64, upstream_sha256='2'*64)


def sample(day, n=8):
    t = int(np.datetime64(day, 'ms').astype('int64')) + np.arange(n)*60000
    return gb.BSlice(t, np.ones((n, 13)), np.zeros((n, 4)), np.arange(n)%2.)


class GateTest(unittest.TestCase):
    def setUp(self):
        self.fit = sample('2022-08-03')
        self.val = sample('2022-10-25')

    def test_seed(self):
        other_e = Key(1, 44, 43, 'X1', 'N')
        other_gate = Key(1, 42, 44, 'X1', 'N')
        other_arm = Key(1, 42, 43, 'X2', 'A')
        self.assertEqual(gb.seed(K), gb.seed(other_e))
        self.assertNotEqual(gb.seed(K), gb.seed(other_gate))
        self.assertEqual(gb.seed(K, 2), gb.seed(other_arm, 2))
        self.assertNotEqual(gb.seed(K, 1), gb.seed(K, 2))
        self.assertEqual(3, len({gb.fingerprint(k, self.fit, self.val, **D)
                                for k in (K, other_e, other_gate)}))

    def test_binding(self):
        fp = gb.fingerprint(K, self.fit, self.val, **D)
        self.fit.z[0, 0] += 1e-14
        self.assertNotEqual(fp, gb.fingerprint(K, self.fit, self.val, **D))
        with self.assertRaises(ValueError):
            gb.fit_gate(K, self.fit, self.val, **D, resume={'fingerprint': fp},
                        on_epoch=lambda x: None)
        with self.assertRaises(ValueError):
            gb.fit_gate(K.parent_key, self.fit, self.val, **D, on_epoch=lambda x: None)
        with self.assertRaises(ValueError):
            gb.fingerprint(K, self.val, self.fit, **D)

    def test_probability(self):
        P = np.arange(8).reshape(2, 4)/8
        w = np.full((2, 4), .25)
        np.testing.assert_array_equal(gb.mix(P, w), P.mean(1))
        with self.assertRaises(ValueError):
            gb.mix(P, w*.5)

    def test_exact(self):
        P = np.ones(2)*.5
        w = np.full((2, 4), .25)
        b = np.ones(2)
        t = self.fit.t[:2]
        out = dict(weights=w, B=b, p=P)
        reference = dict(w_X1_N=w, p_X1_N=P.copy(), B=b, timestamp=t)
        gb.verify_diagonal(K.parent_key, t, out, reference)
        reference['p_X1_N'][1] = np.nextafter(.5, 1.)
        with self.assertRaisesRegex(ValueError, str(t[1])):
            gb.verify_diagonal(K.parent_key, t, out, reference)

    @unittest.skipUnless(find_spec('torch') is not None, 'Torch required on guarded host')
    def test_torch_resume_and_predict(self):
        import torch
        torch.set_num_threads(1)
        torch.use_deterministic_algorithms(True)
        # Reversed validation mapping gives nonzero optimizer state and early stop.
        self.fit.z[:, 0] = 2*self.fit.y-1
        self.val.z[:, 0] = 1-2*self.val.y
        cp = io.BytesIO()
        def stop(s):
            if s['epoch'] == 2:
                torch.save(s, cp)
                raise InterruptedError
        with self.assertRaises(InterruptedError):
            gb.fit_gate(K, self.fit, self.val, **D, on_epoch=stop)
        cp.seek(0)
        state = torch.load(cp, map_location='cpu', weights_only=True)
        a, ha = gb.fit_gate(K, self.fit, self.val, **D, resume=state, on_epoch=lambda x: None)
        b, hb = gb.fit_gate(K, self.fit, self.val, **D, on_epoch=lambda x: None)
        self.assertEqual(ha, hb)
        for key, tensor in a.state_dict().items():
            self.assertTrue(torch.equal(tensor, b.state_dict()[key]))
        p = torch.sigmoid(torch.from_numpy(self.val.z)).numpy()
        h = self.val.H
        weights = {k:v.numpy() for k,v in a.state_dict().items()}
        model = gb.restore_gate(K, weights)
        out = gb.predict_e(K, model, h, p, np.zeros(len(h)))
        np.testing.assert_array_equal(out['joint'], np.tile([0., 0., 1.], (len(h), 1)))
        def calibrate(x, y, *, intercept, penalty):
            self.assertFalse(intercept)
            self.assertEqual(penalty, 1e-4)
            return dict(slope=1., intercept=0.)
        scores = gb.calibrate_c(K, model, h, p, self.val.y, calibrate)
        np.testing.assert_array_equal(out['p'], scores['p'])


if __name__ == '__main__':
    unittest.main()
