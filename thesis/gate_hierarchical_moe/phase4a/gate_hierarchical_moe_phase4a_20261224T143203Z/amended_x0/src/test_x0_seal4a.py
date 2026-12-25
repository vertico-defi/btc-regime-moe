"""Small synthetic files only. Never invoke freeze4a on a workspace."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from adoption_core import UNCHANGED_FIT_SOURCES, sha
import x0_seal4a as seal


def _write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content))
    return sha(path)


class SealTests(unittest.TestCase):
    def setUp(self):
        tmp = Path(__file__).resolve().parents[2] / 'tmp'
        work = tempfile.TemporaryDirectory(dir=tmp if tmp.is_dir() else None)
        self.addCleanup(work.cleanup)
        root = self.root = Path(work.name).resolve()
        prior = root / seal.PRIOR
        proto = _write(root/'PROTOCOL.md', 'fixture')
        for folder in (prior, root):
            src = folder/'phase4a_runner'
            launch = _write(src/'launch.sh', 'launch')
            code = {k: _write(src/'src'/k, k) for k in UNCHANGED_FIT_SOURCES}
            code['training4a.py'] = _write(src/'src/training4a.py', folder == root)
            cfg = {'protocol_sha256': proto, 'versions': {'numpy': 'test'},
                   'status': 'frozen_complete', 'pipeline_integrated': True,
                   'model': {'width': 8}, 'launcher_sha256': launch,
                   'code_sha256': code, 'amendment_sha256': {},
                   'evidence_sha256': {'proof.json': _write(folder/'proof.json', 'ok')}}
            inv = {'src/'+k: v for k, v in code.items()}
            inv['launch.sh'] = launch
            if folder == prior:
                original = _write(prior/seal.DESIGN, cfg)
                code_sha = _write(prior/seal.MANIFEST, inv)
            else:
                self.cfg, self.inv = cfg, inv
        audit = _write(root/seal.AUDIT, {'status':'pass_audit_only', 'design_sha256':original,
                      'eligible':18, 'superseded_candidates':2, 'entries':[{}]*20})
        pins = patch.multiple(seal, OLD_DESIGN=original, OLD_CODE=code_sha, AUDIT_SHA=audit)
        guard = patch.dict(os.environ, {'PHASE4A_GUARD_PID':'test'})
        pins.start()
        self.addCleanup(pins.stop)
        guard.start()
        self.addCleanup(guard.stop)

    def commit(self):
        return seal.seal_amendment(self.root, self.cfg, self.inv)

    def test_resume_and_reject_tampering(self):
        self.assertEqual(self.commit(), self.commit())
        root = self.root
        self.assertEqual(seal.verify_active(root), sha(root / seal.DESIGN))
        for name in (seal.PROPOSAL, seal.SEAL, seal.MANIFEST, seal.DESIGN, seal.AUDIT,
                     'proof.json', seal.PRIOR+'/proof.json', seal.PRIOR+'/'+seal.MANIFEST,
                     'phase4a_runner/src/training4a.py'):
            path = root / name
            before = path.read_bytes()
            path.write_bytes(b'{}')
            with self.assertRaises((ValueError, KeyError)):
                seal.verify_active(root)
            path.write_bytes(before)

    def test_unsealed_design_cannot_be_used(self):
        digest = self.commit()
        (self.root / seal.SEAL).unlink()
        with self.assertRaises(ValueError):
            seal.verify_active(self.root)
        self.assertEqual(self.commit(), digest)

    def test_reject_scientific_change(self):
        self.cfg['model']['width'] = 12
        with self.assertRaises(ValueError):
            self.commit()
        self.assertFalse((self.root / seal.DESIGN).exists())
        self.assertFalse((self.root / seal.SEAL).exists())

    def test_no_overwrite(self):
        path = self.root / seal.DESIGN
        path.write_text('fixture')
        with self.assertRaises(ValueError):
            self.commit()
        self.assertEqual(path.read_text(), 'fixture')
