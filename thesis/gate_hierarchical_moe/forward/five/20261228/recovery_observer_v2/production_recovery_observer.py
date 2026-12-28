"""Read-only classifier for the real production journal; no transition authority.

This does not acquire a writer lock, start a worker, or establish that a
checkpoint is fit for enrollment. Ownership and authorization are separate.
"""
import hashlib
import json
import os
import sqlite3
import stat
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from production_cohort_journal import expand
from production_journal import encode
from standby_journal_attestation import _read_private
import standby_journal_attestation
from transition_recovery import classify


def _read_checkpoint(blob):
    decoder = zlib.decompressobj()
    raw = decoder.decompress(blob, 4 * 1024 * 1024 + 1)
    if len(raw) > 4 * 1024 * 1024 or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
        raise ValueError('invalid checkpoint encoding')
    return expand(json.loads(raw))


def _inspect(base, folder):
    base, folder = Path(base).absolute(), Path(folder).absolute()
    if base.resolve() != base or base.is_symlink() or base.stat().st_uid != os.getuid() or base.stat().st_mode & 0o077:
        raise ValueError('unsafe production base')
    if folder.parent != base or folder.resolve() != folder or folder.is_symlink() or folder.stat().st_uid != os.getuid() or folder.stat().st_mode & 0o077:
        raise ValueError('unsafe production folder')
    generation_raw = _read_private(base / 'generation.json')
    generation = json.loads(generation_raw)
    if set(generation) != {'folder', 'signature_sha256'} or generation['folder'] != folder.name:
        raise ValueError('generation mismatch')
    dbpath = folder / 'paper.sqlite3'
    before = dbpath.stat(follow_symlinks=False)
    if dbpath.resolve() != dbpath or not stat.S_ISREG(before.st_mode) or before.st_uid != os.getuid() or before.st_nlink != 1 or before.st_mode & 0o077:
        raise ValueError('unsafe journal identity')
    db = sqlite3.connect(dbpath.as_uri() + '?mode=ro', uri=True, timeout=1)
    try:
        db.execute('PRAGMA query_only=ON')
        db.execute('BEGIN')
        meta = dict(db.execute("SELECT k,v FROM meta WHERE k IN ('signature','checkpoint')"))
        outer = json.loads(meta['signature'])
        inner = outer['signature']
        if outer.get('scope') != 'production' or inner.get('schema') != 'five_production_v1' or tuple(inner.get('roster', ())) != ('VOL','NET','FIX','GATE','REG'):
            raise ValueError('journal signature or roster mismatch')
        if hashlib.sha256(encode(inner)).hexdigest() != generation['signature_sha256']:
            raise ValueError('signature fingerprint mismatch')
        last = db.execute('SELECT max(t) FROM ticks').fetchone()[0]
        state = None if 'checkpoint' not in meta else _read_checkpoint(meta['checkpoint'])
        phase = classify(state, last)
        plans = db.execute('SELECT id,digest,payload FROM cohort_plans ORDER BY id').fetchall()
        if phase == 'standby_candidate':
            if plans or db.execute('SELECT count(*) FROM decisions').fetchone()[0] or db.execute('SELECT count(*) FROM events').fetchone()[0]:
                raise ValueError('empty standby has orphan plans or trading records')
        else:
            if len(plans) != 1 or plans[0][0] != 'five' or not isinstance(plans[0][2], bytes) or len(plans[0][2]) > 65536 or hashlib.sha256(plans[0][2]).hexdigest() != plans[0][1]:
                raise ValueError('successor cohort plan mismatch')
            plan = json.loads(plans[0][2])
            if set(plan) != {'cohort_id','roster','recipe_sha256','verification_sha256','initial_wealth'} or plan['cohort_id'] != 'five' or plan['roster'] != ['VOL','NET','FIX','GATE','REG'] or type(plan['initial_wealth']) not in (int,float) or plan['initial_wealth'] != 10000:
                raise ValueError('invalid successor cohort plan')
            if any(not isinstance(plan[k], str) or len(plan[k]) != 64 or any(c not in '0123456789abcdef' for c in plan[k]) for k in ('recipe_sha256','verification_sha256')):
                raise ValueError('invalid successor plan fingerprints')
    finally:
        db.close()
    after = dbpath.stat(follow_symlinks=False)
    if (before.st_dev, before.st_ino, before.st_nlink) != (after.st_dev, after.st_ino, after.st_nlink) or _read_private(base / 'generation.json') != generation_raw:
        raise ValueError('journal identity changed during observation')
    return {'status': phase, 'checkpoint_ms': last, 'ownership_verified': False,
            'limitations': ['Read-only classification is not ownership, authorization or permission to enroll.', 'State may change immediately after observation.']}


def inspect_production(folder):
    """Classify one existing production folder without making any writes."""
    return _inspect(ROOT / 'production', folder)


def inspect_current_standby():
    """Bind an empty standby classification to the actual live writer lock.

    This verifies ownership at observation only; it provides no authority to
    transition, enroll, stop services or recover an active successor.
    """
    state_path = ROOT / 'production' / 'standby_supervisor.json'
    state_raw = _read_private(state_path)
    state = json.loads(state_raw)
    folder = Path(state['folder']).absolute()
    if folder.parent != ROOT / 'production' or folder.resolve() != folder or folder.is_symlink():
        raise ValueError('unsafe standby folder')
    first = standby_journal_attestation.inspect(state, json.loads(_read_private(folder / 'panel.json')))
    result = inspect_production(folder)
    second = standby_journal_attestation.inspect(state, json.loads(_read_private(folder / 'panel.json')))
    if _read_private(state_path) != state_raw or result['status'] != 'standby_candidate' or first['status'] != 'standby_empty_journal_and_lock_verified_only' or second['status'] != first['status'] or first['worker_pid'] != second['worker_pid'] or first['worker_start_ticks'] != second['worker_start_ticks']:
        raise ValueError('standby identity or state changed during observation')
    result.update(ownership_verified=True, worker_pid=second['worker_pid'], worker_start_ticks=second['worker_start_ticks'])
    result['limitations'] = ['Ownership is a point-in-time standby observation only.', 'Not authorization to transition, enroll, stop services or recover an active successor.']
    return result
