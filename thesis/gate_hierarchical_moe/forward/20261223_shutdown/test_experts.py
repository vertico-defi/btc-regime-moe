"""Numerical tests for the pinned, user-supplied private model snapshots.

For full tests set PHASE3A_ZIP and PHASE3B_ZIP to the two review ZIP paths.
These tests never run code inside either archive.
"""
import io
import json
import math
import os
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

import numpy as np

if __package__:
    from .experts import Experts
else:
    from experts import Experts


def _find(env, name):
    if os.environ.get(env):
        return Path(os.environ[env]).expanduser()
    root = Path(__file__).resolve().parent
    for folder in (root, Path.home() / "TradingUni" / "experiments" / "gate_hierarchical_moe_phase3a_20261221T222741Z", Path.home() / "TradingUni" / "experiments" / "gate_hierarchical_moe_phase3b_20261222T220651Z", Path.home() / "Downloads"):
        if (folder / name).is_file():
            return folder / name
    return None


A = _find("PHASE3A_ZIP", "phase3a_four_expert_review_small.zip")
B = _find("PHASE3B_ZIP", "phase3b_joint_moe_review_small.zip")
CASES = (
    ([0., 0., 0., 0.], [0., 0., 0., 0., 0.]),
    ([-0.8, 1.3, 1.8, -1.3], [-.65, .4, .32, 1, 0]),
    ([1.2, 0.55, -0.85, 0.], [.7, 1.1, -.5, 0, 1]),
    ([-3.4, -2.7, 1.0, 2.7], [2.4, 5., 1.2, 1, 1]),
)


def _values(z, path):
    with np.load(io.BytesIO(z.read(path + "/selected.npz")), allow_pickle=False) as data:
        return {key: data[key].tolist() for key in data.files}


def _reference(arr, x, prefix=""):
    """Independent scalar arithmetic with the saved PyTorch tensor ordering."""
    def linear(layer, vec):
        w = arr[prefix + layer + ".weight"]
        b = arr[prefix + layer + ".bias"]
        return [math.fsum([bias] + [wij * v for wij, v in zip(row, vec)])
                for row, bias in zip(w, b)]
    first = linear("0", x)
    if prefix + "2.weight" in arr:
        return linear("2", [math.tanh(v) for v in first])
    return first


def _sig(x):
    return 0.5 * (math.tanh(x / 2.0) + 1.0)


class ArchiveChecks(unittest.TestCase):
    def test_bad_ids_rejected(self):
        with self.assertRaises(ValueError):
            Experts(None)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wrong.zip"
            path.write_bytes(b"not the verified model")
            for paths in ((path, None), (None, path)):
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    Experts(*paths)


@unittest.skipUnless(A is not None or B is not None, "Set PHASE3A_ZIP or PHASE3B_ZIP")
class InferenceChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = Experts(A, B)

    def test_invalid_inputs(self):
        raw, h = CASES[0]
        for x, ctx, seed in [(raw[:-1], h, 42), (raw, h[:-1], 42), (raw, [0]*4+[2], 42),
                             ([np.inf]*4, h, 42), (raw, [np.nan]*5, 43), (raw, h, 41)]:
            with self.assertRaises(ValueError):
                self.model.predict(x, ctx, seed)

    def test_against_independent_scalar_evaluation(self):
        za = ZipFile(A) if A else None
        zb = ZipFile(B) if B else None
        if za:
            self.addCleanup(za.close)
        if zb:
            self.addCleanup(zb.close)
        z = za or zb
        root = "models" if za else "inherited/models"
        scaler = json.loads(z.read(root+"/fold3_scaler.json"))
        for seed in (42,43,44):
            key = "fold3_seed"+str(seed)
            heads = [_values(z, f"{root}/{key}/{slot}") for slot in ("E1","E2","E3","E4","S")]
            gates = {}
            if za:
                gates = {k:_values(za,f"allocators/{key}/{k}") for k in ("A","N")}
            if zb:
                gates.update({k:_values(zb,f"fits/{key}/{k}") for k in ("Nf","Af","Nj","Aj")})
            for raw, h in CASES:
                with self.subTest(seed=seed, raw=raw):
                    got = self.model.predict(raw, h, seed)
                    self.assertEqual(set(got), {"F","S",*gates})
                    x = [0. if c else (v-m)/s for v,m,s,c in
                         zip(raw+h,scaler["mean"],scaler["scale"],scaler["constant"])]
                    base = [_sig(_reference(nn,x)[0]) for nn in heads]
                    self.assertAlmostEqual(got["S"]["p"], base[-1], delta=1e-12)
                    self.assertIsNone(got["S"]["weights"])
                    for name in ("F", *gates):
                        if name == "F":
                            probs, logits = base[:4], [0.]*4
                        elif name in ("N", "A"):
                            probs, logits = base[:4], _reference(gates[name],h)
                        else:
                            probs = [_sig(_reference(gates[name],x,f"bank.{i}.")[0]) for i in range(4)]
                            logits = _reference(gates[name],h,"router.")
                        e = [math.exp(t) for t in logits]
                        w = [t/math.fsum(e) for t in e]
                        p = math.fsum(t*v for t,v in zip(w, probs))
                        np.testing.assert_allclose(got[name]["experts"], probs, rtol=0, atol=1e-12)
                        np.testing.assert_allclose(got[name]["weights"], w, rtol=0, atol=1e-12)
                        self.assertAlmostEqual(got[name]["p"],p,delta=1e-12)
                        self.assertAlmostEqual(sum(got[name]["weights"]),1,delta=1e-12)

    @unittest.skipUnless(A and B, "Set both archive paths")
    def test_separate_loading_and_epoch_zero(self):
        a,b = Experts(A), Experts(None,B)
        for raw,h in CASES:
            for seed in self.model.seeds:
                left,right = a.predict(raw,h,seed), b.predict(raw,h,seed)
                self.assertEqual(left["F"],right["F"])
                self.assertEqual(left["S"],right["S"])
                self.assertEqual({**left, **right},self.model.predict(raw,h,seed))
                if seed in (42,43):
                    self.assertEqual(right["Nf"],right["F"])
                if seed == 43:
                    self.assertEqual(right["Af"],right["F"])


if __name__ == "__main__":
    unittest.main()
