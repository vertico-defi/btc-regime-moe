"""Build aggregate-only sufficient counts after the annual lock is verified.

Run only as a worker owned by the Phase 5A resource supervisor. The output
contains no timestamps, observations, predictions, or individual trade records.
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'phase5a_runner/src'
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(SRC))
import numpy as np
import annual_lock5a
import core5a
import diagnostics5a
import hmmfit5a
from keys5a import Key
from worker5a import Context
from offline_aggregate5a import STATES, verify


def histogram_room(P, base, regime, b):
    lo, hi = P.min(axis=1), P.max(axis=1)
    screen = b >= .20
    p0, ph = np.sum(P * base, axis=1), np.sum(P * regime, axis=1)
    def side(p):
        return np.where(screen, np.where(p <= .45, -1, np.where(p >= .55, 1, 0)), 0)
    columns = (screen, lo <= .45, hi > .45, lo < .55, hi >= .55,
               lo == .45, hi <= .55, hi == .55, lo >= .45, side(p0), side(ph))
    matrix = np.column_stack(columns).astype(np.int8, copy=False)
    unique, counts = np.unique(matrix, axis=0, return_counts=True)
    return [[int(n), *map(int, row)] for row, n in zip(unique, counts)]


def matching_histogram(left, right):
    lt, rt = left['trades'], right['trades']
    l = {int(row['entry']): row for row in lt}
    r = {int(row['entry']): row for row in rt}
    if len(l) != len(lt) or len(r) != len(rt):
        raise ValueError('duplicate fill timestamp')
    lfills = set(map(int, lt['index'])); rfills = set(map(int, rt['index']))
    events = {'same': 0, 'opposite': 0,
              'left_only': dict.fromkeys(STATES, 0), 'right_only': dict.fromkeys(STATES, 0)}
    def category(i, other, fills):
        if other['position'][i] != 0: return 'other_occupied'
        if not other['available'][i] and other['pending'][i] != 0: return 'other_pending'
        if not other['available'][i]: return 'other_unavailable'
        if other['orders'][i] and i not in fills: return 'other_cancelled'
        if other['calls'][i] == 0: return 'other_abstained'
        raise ValueError('unexplained unmatched fill')
    for timestamp in l.keys() | r.keys():
        a, b = l.get(timestamp), r.get(timestamp)
        if a is not None and b is not None:
            events['same' if a['side'] == b['side'] else 'opposite'] += 1
        elif a is not None:
            events['left_only'][category(int(a['index']), right, rfills)] += 1
        else:
            events['right_only'][category(int(b['index']), left, lfills)] += 1
    calls = np.column_stack((left['calls'], right['calls']))
    unique, counts = np.unique(calls, axis=0, return_counts=True)
    signals = [[int(v[0]), int(v[1]), int(n)] for v, n in zip(unique, counts)]
    return events, signals


def main():
    ctx = Context()
    core = core5a.Core(ROOT, ctx.guard)
    design = core.design()
    locked = annual_lock5a.verify(ROOT, design, ctx.guard)
    records = {r['key']: r for r in json.loads((ROOT / annual_lock5a.REL).read_text())['records']}
    diagnostic_path = ROOT / 'review/diagnostics/AGGREGATE.json'
    diagnostic = json.loads(diagnostic_path.read_text())
    if diagnostic['annual_lock_sha256'] != locked['sha256'] or diagnostic['status'] != 'pass_post_lock_diagnostics':
        raise ValueError('unverified diagnostic or annual lock')
    reader = diagnostics5a.Diagnostics(core)
    room, matching = [], []
    for f in (1, 2, 3):
        end = int(datetime(2023 + f, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)
        for e in (42, 43, 44):
            E = core.parent.evaluation(core.prior_key(f, e, e, 'X1', 'A'))
            eligible = E.t + 600200 < end
            for g in (42, 43, 44):
                core._guard()
                values = {(condition, arm): reader._inputs(Key(f, e, g, condition, arm), E, records)
                          for condition in ('X1', 'X1H') for arm in ('A', 'N')}
                for arm in ('A', 'N'):
                    w0, _, a0 = values[('X1', arm)]; wh, _, ah = values[('X1H', arm)]
                    room.append({'key': [f, e, g, arm], 'bins': histogram_room(E.P[eligible], w0[eligible], wh[eligible], E.b[eligible])})
                    events, signals = matching_histogram(a0, ah)
                    matching.append({'key': [f, e, g, 'X1H_minus_X1_' + arm], 'events': events, 'signals': signals})
                for condition in ('X1', 'X1H'):
                    events, signals = matching_histogram(values[(condition, 'A')][2], values[(condition, 'N')][2])
                    matching.append({'key': [f, e, g, condition + '_N_minus_A'], 'events': events, 'signals': signals})
                print(json.dumps({'fold': f, 'upstream_seed': e, 'gate_seed': g, 'room': len(room), 'matching': len(matching)}), flush=True)
    result = {'schema': 'phase5a-supplement-contingencies-v1', 'design_sha256': design,
              'annual_lock_sha256': locked['sha256'], 'diagnostics_sha256': hmmfit5a.sha(diagnostic_path),
              'room': room, 'matching': matching}
    if len(room) != 54 or len(matching) != 108:
        raise ValueError('sufficient-statistics inventory mismatch')
    verification = verify(result, diagnostic['routing_room'], diagnostic['trade_matching'])
    path = ROOT / 'supplement/sufficient_counts.json'
    data = (json.dumps(result, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()
    hmmfit5a._write_once(path, data)
    evidence = {'status': verification['status'], 'design_sha256': design,
                'annual_lock_sha256': locked['sha256'], 'sufficient_sha256': hmmfit5a.sha(path),
                'counts': verification, 'privacy': 'joint category counts only; no individual records'}
    hmmfit5a._write_once(ROOT / 'supplement/SUFFICIENT_VERIFIED.json', (json.dumps(evidence, sort_keys=True) + '\n').encode())
    print(json.dumps(evidence, sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
