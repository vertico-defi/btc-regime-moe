"""Adopt only the 18 unaffected 1/42 fits after the amended seal is verified.

Source files are read only. The new selection receipt carries its own identity
and binds the audited historical selection. Only selected NPZ bytes are copied.
"""
import hashlib
import json
import os
from pathlib import Path
import tempfile

from adoption_core import sha, verify_candidate

PRIOR_SHA = '76f57b20bad1ca89198bf0a65ff0089295923ae208a32a3f705cb0fe183343c3'
AUDIT_SHA = 'c39b238cf1a90a51b2aa46408a3ae08b8a446133cd58253cf45a59565a80957a'
CELL = 'fold1_seed42'
ALL = {(c, m) for c in ('X0', 'X1', 'X2', 'X3') for m in ('A', 'N')}
ALL |= {(c, 'E'+i) for c in ('X0', 'X1', 'X3') for i in '1234'}
ELIGIBLE = ALL - {('X0', 'A'), ('X0', 'N')}


def _require(ok, message):
    if not ok:
        raise ValueError('X0 adoption: ' + message)


def _fingerprint(ident):
    return hashlib.sha256(json.dumps(ident, sort_keys=True).encode()).hexdigest()


def _json(path):
    _require(path.is_file() and not path.is_symlink(), 'unsafe or missing ' + path.name)
    return json.loads(path.read_bytes())


def _inside(root, path):
    _require(path.is_relative_to(root) and path.resolve() == path, 'unsafe path')
    return path


def _create(path, data):
    # Publish an fsynced copy without replacing any existing target, even on a race.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
        tmp.flush()
        os.fsync(tmp.fileno())
    try:
        os.link(tmp.name, path)
    finally:
        os.unlink(tmp.name)
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _check(root, ident, fp, dest, create):
    key = (ident['condition'], ident['model'])
    _require((ident['fold'], ident['seed']) == (1, 42) and key in ELIGIBLE, 'wrong key')
    rel = Path('models', CELL, *key)
    _require(dest == _inside(root, root / rel), 'model destination mismatch')
    prior = root / 'amendments/x0_full_clock/prior'
    src = _inside(root, prior / rel)
    _inside(root, src / 'checkpoints')
    old, new = prior / 'DESIGN_FROZEN.json', root / 'DESIGN_FROZEN.json'
    audit_path = root / 'x0_fit_adoption_audit.json'
    audit = _json(audit_path)
    _require(sha(audit_path) == AUDIT_SHA and sha(old) == PRIOR_SHA, 'unexpected predecessor')
    entries = {(e['condition'], e['model']): e for e in audit['entries']}
    _require(set(entries) == ALL and len(audit['entries']) == 20 and
             {k for k,e in entries.items() if e['substantively_eligible_for_adoption']} == ELIGIBLE,
             'unexpected audit inventory')
    entry = entries[key]
    sp = Path('models/fold1_scalers.json')
    before, after = _json(prior / sp), _json(root / sp)
    _require(sha(prior / sp) == audit['scaler_sha256'] and before['design'] == PRIOR_SHA and
             before['fold'] == 1 and after == dict(before, design=sha(new)), 'scaler mismatch')
    evidence = verify_candidate(old, new, audit_path, entry, src,
                                ident['training_sha256'], ident['validation_sha256'])
    m = _json(src / 'COMMIT.json')
    head = _json(src / 'checkpoints/HEAD.json')
    source_id = dict(ident, design=PRIOR_SHA, scaler=audit['scaler_sha256'])
    _require(ident['design'] == evidence['target_design_sha256'] and
             ident['scaler'] == sha(root / sp) and fp == _fingerprint(ident), 'target fingerprint')
    _require(m['status'] == 'selected' and m['ident'] == source_id and
             m['fingerprint'] == head['fingerprint'] == _fingerprint(source_id) and
             m['best_epoch'] == entry['selected_epoch'] and
             m['final_epoch'] == entry['final_epoch'] == head['epoch'] == len(m['history']),
             'old selection, history or key mismatch')
    evidence.update(audit_sha256=AUDIT_SHA, source_fingerprint=m['fingerprint'],
                    source_scaler_sha256=source_id['scaler'], source_cell=CELL)
    expected = dict(m, ident=ident, fingerprint=fp, adoption=evidence)
    payload = (json.dumps(expected, sort_keys=True, allow_nan=False) + '\n').encode()
    commit, selected = dest/'COMMIT.json', dest/'selected.npz'
    _require(not (dest/'checkpoints').exists() and not (dest/'checkpoints').is_symlink(),
             'target contains training state')
    _require(not selected.is_symlink() and not commit.is_symlink(), 'unsafe target')
    if create and not commit.exists():
        dest.mkdir(parents=True, exist_ok=True, mode=0o700)
        if not selected.exists():
            data = (src / 'selected.npz').read_bytes()
            _require(hashlib.sha256(data).hexdigest() == m['selected_sha256'], 'source changed')
            _create(selected, data)
        _require(selected.is_file() and sha(selected) == m['selected_sha256'] and
                 not selected.samefile(src/'selected.npz'), 'partial target mismatch')
        _create(commit, payload)
    _require(commit.is_file() and commit.read_bytes() == payload and selected.is_file() and
             not selected.samefile(src/'selected.npz') and sha(selected) == m['selected_sha256'],
             'adopted model mismatch')


def adopt_if_eligible(root, ident, fingerprint, path):
    """Call after training inputs are hashed and before restoring any cache."""
    if ((ident['fold'], ident['seed']) != (1, 42) or
            (ident['condition'], ident['model']) not in ELIGIBLE):
        return False
    _check(Path(root).resolve(), ident, fingerprint, Path(path).absolute(), True)
    return True


def verify_all_adoptions(root):
    """Read-only final audit. Refuse missing, relabelled and extra adoptions."""
    root = Path(root).resolve()
    expected = {root/'models'/CELL/c/m/'COMMIT.json' for c,m in ELIGIBLE}
    found = set()
    for commit in (root/'models').glob('*/*/*/COMMIT.json'):
        d = _json(_inside(root, commit))
        if 'adoption' in d:
            _require(commit in expected, 'unexpected adoption')
            _check(root, d['ident'], d['fingerprint'], commit.parent, False)
            found.add(commit)
    _require(found == expected, 'missing adoption')
    return {'adopted': len(found), 'adopted_experts': 12, 'adopted_gates': 6}
