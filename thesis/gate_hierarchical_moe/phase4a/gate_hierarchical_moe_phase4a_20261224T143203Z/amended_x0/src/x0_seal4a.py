"""Hash-link the amended runner to the preserved Phase 4A predecessor.

Only freeze4a.freeze invokes seal_amendment, after the full rehearsal checks.
verify_active is read-only. No adoption, fitting or process control here.
"""
import json
import os
import tempfile
from pathlib import Path

from adoption_core import sha, verify_design_pair
from amendment_validation import verify_legacy, verify_proposal, verify_seal

PRIOR = 'amendments/x0_full_clock/prior'
DESIGN = 'DESIGN_FROZEN.json'
MANIFEST = 'CODE_MANIFEST.json'
PROPOSAL = 'x0_amendment_proposal.json'
SEAL = 'x0_amendment_seal.json'
AUDIT = 'x0_fit_adoption_audit.json'
OLD_DESIGN = '76f57b20bad1ca89198bf0a65ff0089295923ae208a32a3f705cb0fe183343c3'
OLD_CODE = '2939a133b11135c584ce2b8ba136465d34d85eb5ad18d98a197907392a4a44f8'
AUDIT_SHA = 'c39b238cf1a90a51b2aa46408a3ae08b8a446133cd58253cf45a59565a80957a'


def _check(ok, message):
    if not ok:
        raise ValueError('X0 amendment: ' + message)


def _file(root, name, digest=None):
    path = root / name
    _check(path.is_file() and path.resolve() == path and path.is_relative_to(root),
           'missing or unsafe ' + str(name))
    if digest is not None:
        _check(sha(path) == digest, 'changed ' + str(name))
    return path


def _read(path):
    return json.loads(path.read_bytes())


def _commit(path, payload):
    """Durably create each new object once, never replace a predecessor."""
    data = (json.dumps(payload, sort_keys=True, allow_nan=False) + '\n').encode()
    if not path.exists():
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
    _check(_file(path.parent, path.name).read_bytes() == data,
           'conflicting immutable ' + path.name)


def _inventory(root, design, inventory):
    code = design['code_sha256']
    expected = {'src/' + k: v for k, v in code.items()}
    expected['launch.sh'] = design['launcher_sha256']
    _check(inventory == expected, 'manifest and design disagree')
    runner = root / 'phase4a_runner'
    _check({p.name for p in (runner / 'src').glob('*.py')} == set(code),
           'source inventory mismatch')
    for name, digest in expected.items():
        _file(runner, name, digest)
    for name, digest in design['evidence_sha256'].items():
        _file(root, name, digest)


def _parent(root):
    prior = root / PRIOR
    _check(prior.resolve() == prior, 'unsafe parent directory')
    old = _read(_file(prior, DESIGN, OLD_DESIGN))
    _inventory(prior, old, _read(_file(prior, MANIFEST, OLD_CODE)))
    _file(root, 'PROTOCOL.md', old['protocol_sha256'])
    audit = _read(_file(root, AUDIT, AUDIT_SHA))
    _check(audit.get('status') == 'pass_audit_only' and
           audit.get('design_sha256') == OLD_DESIGN and
           (len(audit['entries']), audit['eligible'], audit['superseded_candidates']) ==
           (20, 18, 2), 'unexpected adoption audit')
    return old, verify_legacy(root, old)


def _proposal(old, new):
    verify_design_pair(old, new)
    _check(new['launcher_sha256'] == old['launcher_sha256'], 'launcher changed')
    _check(set(new['evidence_sha256']) == set(old['evidence_sha256']) | {AUDIT}
           and new['evidence_sha256'][AUDIT] == AUDIT_SHA, 'evidence inventory')
    before, after = old['code_sha256'], new['code_sha256']
    changes = {k: {'old_sha256': before.get(k), 'new_sha256': after.get(k)}
               for k in set(before) | set(after) if before.get(k) != after.get(k)}
    _check(bool(changes), 'no code changes')
    return {
        'schema': 'phase4a-implementation-amendment-v1',
        'scientific_definition_changed': False,
        'original_design_sha256': OLD_DESIGN,
        'original_code_manifest_sha256': OLD_CODE,
        'code_changes': changes,
        'evidence_sha256': {AUDIT: AUDIT_SHA},
        'reason': 'Subset-first X0 logits differed. Restore exact Phase 3A full-clock inference.',
        'affected_dependencies': ['B0 streams', 'X0 A and N', 'C calibration', 'E streams', 'replay'],
        'retained_artifacts': ['prior design, source and evidence', '20 original selected fits'],
        'eligible_reuse': ['18 audited fold1_seed42 fits subject to per-key checks'],
        'regenerate': ['X0 gates from correct inputs', 'streams', 'pilot', 'downstream outputs']
    }


def _validated(root):
    old, legacy = _parent(root)
    new = _read(_file(root, DESIGN))
    _inventory(root, new, _read(_file(root, MANIFEST)))
    plan = _file(root, PROPOSAL)
    _check(_read(plan) == _proposal(old, new), 'proposal content')
    _check(new['amendment_sha256'] == {'legacy': legacy, PROPOSAL: sha(plan)},
           'amendment chain')
    result = verify_proposal(root, root / PRIOR / DESIGN, root / DESIGN, plan)
    receipt = {'status': 'sealed', 'predecessor_design_sha256': OLD_DESIGN,
               'proposal_sha256': result['proposal_sha256'],
               'amended_design_sha256': result['proposed_design_sha256'],
               'code_manifest_sha256': sha(root / MANIFEST)}
    return result, receipt


def verify_active(root):
    root = Path(root).resolve()
    result, expected = _validated(root)
    seal = _file(root, SEAL)
    _check(_read(seal) == expected, 'seal content')
    verify_seal(result, seal)
    return expected['amended_design_sha256']


def seal_amendment(root, payload, inventory):
    """Call under the original guard after freeze4a's full evidence checks."""
    _check(bool(os.environ.get('PHASE4A_GUARD_PID')), 'guard required')
    root = Path(root).resolve()
    old, legacy = _parent(root)
    _check(payload['amendment_sha256'] == legacy, 'unexpected legacy amendment')
    new = dict(payload, predecessor_design_sha256=OLD_DESIGN,
               evidence_sha256={**payload['evidence_sha256'], AUDIT: AUDIT_SHA})
    _inventory(root, new, inventory)
    plan = _proposal(old, new)
    if (root / SEAL).exists():
        verify_active(root)
    if (root / DESIGN).exists():
        _file(root, MANIFEST)
        _file(root, PROPOSAL)
    _commit(root / PROPOSAL, plan)
    new['amendment_sha256'] = {'legacy': legacy, PROPOSAL: sha(root / PROPOSAL)}
    _commit(root / MANIFEST, inventory)
    _commit(root / DESIGN, new)
    _, receipt = _validated(root)
    _commit(root / SEAL, receipt)
    return verify_active(root)
