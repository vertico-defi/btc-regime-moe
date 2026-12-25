"""Isolated test of adoption paths, source pinning and interrupted publication."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from adoption_core import UNCHANGED_FIT_SOURCES, sha
import x0_adopt4a as mod


def put(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj))
    return sha(path)


class AdoptionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        r = self.root = Path(temp.name).resolve()
        p = self.prior = r/'amendments/x0_full_clock/prior'
        orig = dict(status='frozen_complete', pipeline_integrated=True,
                    code_sha256=dict.fromkeys(UNCHANGED_FIT_SOURCES, 'a'*64))
        dh = put(p/'DESIGN_FROZEN.json', orig)
        self.scaler = Path('models/fold1_scalers.json')
        scaler = dict(fold=1, design=dh, scalers={'price': [2., 3.]})
        sh = put(p/self.scaler, scaler)
        entries = []
        self.targets = {}
        for j, (cond, kind) in enumerate(sorted(mod.ALL)):
            rel = Path('models', mod.CELL, cond, kind)
            src = p/rel
            (src/'checkpoints').mkdir(parents=True)
            cp = src/'checkpoints/epoch_001.pt'
            cp.write_bytes(str(j).encode())  # intentionally not a Torch pickle
            ck = sha(cp)
            selected = src/'selected.npz'
            np.savez(selected, weight=np.array([float(j)]))
            h = hashlib.sha256(b'identical inputs across slots').hexdigest()
            ident = dict(design=dh, scaler=sh, fold=1, seed=42, condition=cond,
                         model=kind, training_sha256=h, validation_sha256=h)
            fp = hashlib.sha256(json.dumps(ident, sort_keys=True).encode()).hexdigest()
            put(src/'checkpoints/HEAD.json', dict(file=cp.name, epoch=1, sha256=ck, fingerprint=fp))
            mh = put(src/'COMMIT.json', dict(status='selected', ident=ident, fingerprint=fp,
                     selected_sha256=sha(selected), best_epoch=1, final_epoch=1, history=[{'epoch':1}]))
            entries.append(dict(condition=cond, model=kind, commit_sha256=mh, checkpoint_sha256=ck,
                                training_sha256=h, validation_sha256=h, selected_sha256=sha(selected),
                                selected_epoch=1, final_epoch=1,
                                substantively_eligible_for_adoption=(cond, kind) in mod.ELIGIBLE))
            self.targets[cond,kind] = (ident, r/rel)
        key = 'x0_fit_adoption_audit.json'
        ah = put(r/key, dict(status='pass_audit_only', design_sha256=dh, scaler_sha256=sh, entries=entries))
        newh = put(r/'DESIGN_FROZEN.json', dict(orig, predecessor_design_sha256=dh,
                                                 evidence_sha256={key: ah}))
        newsc = put(r/self.scaler, dict(scaler, design=newh))
        for ident, _ in self.targets.values():
            ident.update(design=newh, scaler=newsc)
        pins = patch.multiple(mod, PRIOR_SHA=dh, AUDIT_SHA=ah)
        pins.start()
        self.addCleanup(pins.stop)

    def adopt(self, key=('X1','E1')):
        i, dest = self.targets[key]
        return mod.adopt_if_eligible(self.root, i, mod._fingerprint(i), dest)

    def test_inventory_and_replay(self):
        for key in mod.ALL:
            self.assertEqual(self.adopt(key), key in mod.ELIGIBLE)
        self.assertEqual(mod.verify_all_adoptions(self.root)['adopted'], 18)
        _, path = self.targets['X1','E1']
        cm = path/'COMMIT.json'
        inode = cm.stat().st_ino
        self.assertTrue(self.adopt())
        self.assertEqual(cm.stat().st_ino, inode)
        self.assertFalse((path/'checkpoints').exists())
        extra = self.root/'models/fold1_seed43/X1/E1/COMMIT.json'
        put(extra, json.loads(cm.read_bytes()))
        with self.assertRaises(ValueError):
            mod.verify_all_adoptions(self.root)
        extra.unlink()
        cm.unlink()
        with self.assertRaises(ValueError):
            mod.verify_all_adoptions(self.root)
        self.assertFalse(cm.exists())
        self.assertTrue(self.adopt())  # complete interrupted selected-only write
        (path/'selected.npz').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.adopt()
        self.assertEqual((path/'selected.npz').read_bytes(), b'changed')

    def test_key_and_scaler_checks(self):
        i, dest = self.targets['X1','E1']
        j = dict(i, model='E2')
        with self.assertRaises(ValueError):
            mod.adopt_if_eligible(self.root,j,mod._fingerprint(j),dest)
        self.assertFalse(mod.adopt_if_eligible(self.root,dict(i,seed=43),'unused',dest))
        with self.assertRaises(ValueError):
            mod.adopt_if_eligible(self.root,i,'stale',dest)
        p = self.root/self.scaler
        i['scaler'] = put(p, dict(json.loads(p.read_bytes()), scalers={'price': [99.,3.]}))
        with self.assertRaises(ValueError):
            self.adopt()
        self.assertFalse(dest.exists())

    def test_wrong_input_hash_and_tampered_checkpoint(self):
        i, dest = self.targets['X1','E1']
        j = dict(i, training_sha256='0'*64)
        with self.assertRaises(ValueError):
            mod.adopt_if_eligible(self.root,j,mod._fingerprint(j),dest)
        cp = self.prior/dest.relative_to(self.root)/'checkpoints/epoch_001.pt'
        cp.write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.adopt()
        self.assertFalse(dest.exists())

    def test_symlink_fails(self):
        _, dest = self.targets['X1','E1']
        dest.parent.mkdir(parents=True)
        dest.symlink_to(self.prior/dest.relative_to(self.root), target_is_directory=True)
        with self.assertRaises(ValueError):
            self.adopt()


if __name__ == '__main__':
    unittest.main()
