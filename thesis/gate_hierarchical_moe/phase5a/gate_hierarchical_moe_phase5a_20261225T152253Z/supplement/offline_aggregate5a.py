"""Independent reducers for privacy-preserving Phase 5A sufficient counts.

This supplementary verifier consumes joint category counts, not prices,
timestamps, predictions, orders, or individual trade records.
"""
import json

STATES = ('other_occupied', 'other_pending', 'other_unavailable',
          'other_cancelled', 'other_abstained')


def room(rows):
    out = dict.fromkeys(('eligible', 'p20', 'reachable', 'both_sides',
                         'threshold_only', 'actual_changed'), 0)
    for row in rows:
        (count, screen, lo_le_45, hi_gt_45, lo_lt_55, hi_ge_55,
         lo_eq_45, hi_le_55, hi_eq_55, lo_ge_45, side0, sideh) = row
        if type(count) is not int or count < 0 or any(v not in (0, 1) for v in row[1:10]) or side0 not in (-1, 0, 1) or sideh not in (-1, 0, 1):
            raise ValueError('invalid routing contingency')
        reachable = bool(screen and ((lo_le_45 and hi_gt_45) or (lo_lt_55 and hi_ge_55)))
        out['eligible'] += count
        out['p20'] += count * screen
        out['reachable'] += count * reachable
        out['both_sides'] += count * bool(screen and lo_le_45 and hi_ge_55)
        out['threshold_only'] += count * bool(reachable and ((lo_eq_45 and hi_le_55) or (hi_eq_55 and lo_ge_45)))
        out['actual_changed'] += count * bool(side0 != sideh)
    out['changed_over_reachable'] = (out['actual_changed'] / out['reachable'] if out['reachable'] else None)
    return out


def matching(events, signals):
    if set(events) != {'same', 'opposite', 'left_only', 'right_only'}:
        raise ValueError('invalid matching event categories')
    left = events['left_only']; right = events['right_only']
    if set(left) != set(STATES) or set(right) != set(STATES):
        raise ValueError('invalid unmatched-state categories')
    values = [events['same'], events['opposite'], *left.values(), *right.values()]
    if any(type(x) is not int or x < 0 for x in values):
        raise ValueError('invalid matching count')
    common, opposite = events['same'], events['opposite']
    l, r = sum(left.values()), sum(right.values())
    signal_counts = dict.fromkeys(('both_zero', 'same_nonzero', 'left_only', 'right_only', 'opposite'), 0)
    for sl, sr, n in signals:
        if sl not in (-1, 0, 1) or sr not in (-1, 0, 1) or type(n) is not int or n < 0:
            raise ValueError('invalid call contingency')
        category = ('both_zero' if sl == sr == 0 else
                    'same_nonzero' if sl == sr else
                    'left_only' if sl and not sr else
                    'right_only' if sr and not sl else 'opposite')
        signal_counts[category] += n
    return {'left_entries': common + opposite + l, 'right_entries': common + opposite + r,
            'common_same': common, 'opposite': opposite,
            'left_fills': common + opposite + l, 'right_fills': common + opposite + r,
            'common_same_side': common, 'simultaneous_opposite': opposite,
            'left_only': l, 'right_only': r, 'fill_union': common + opposite + l + r,
            'left_only_other_state': left, 'right_only_other_state': right,
            'assumed_flat_calls': signal_counts}


def verify(sufficient, room_rows, matching_rows):
    if sufficient.get('schema') != 'phase5a-supplement-contingencies-v1':
        raise ValueError('invalid sufficient-statistics schema')
    for field, targets, reducer in (('room', room_rows, lambda x: room(x['bins'])),
                                    ('matching', matching_rows, lambda x: matching(x['events'], x['signals']))):
        rows = sufficient[field]
        if len(rows) != len(targets):
            raise ValueError(field + ' inventory mismatch')
        seen = set()
        for src, dst in zip(rows, targets):
            key = tuple(src['key'])
            if key in seen:
                raise ValueError('duplicate ' + field + ' key')
            seen.add(key)
            actual_key = ((dst['fold'], dst['upstream_seed'], dst['gate_seed'], dst['arm']) if field == 'room'
                          else (dst['fold'], dst['upstream_seed'], dst['gate_seed'], dst['comparison']))
            if key != actual_key:
                raise ValueError(field + ' key mismatch')
            for name, value in reducer(src).items():
                if dst.get(name) != value:
                    raise ValueError(field + ' mismatch: ' + str(key) + ' ' + name)
    return {'status': 'pass_independent_contingency_reduction', 'room_comparisons': len(room_rows),
            'matching_comparisons': len(matching_rows)}


if __name__ == '__main__':
    import hashlib
    import os
    from pathlib import Path
    here = Path(__file__).resolve().parent
    parent_net = os.environ.get('PHASE5A_PARENT_NETNS')
    if parent_net and os.readlink('/proc/self/ns/net') == parent_net:
        raise ValueError('network isolation not established')
    sufficient = json.loads((here / 'sufficient_counts.json').read_text())
    provenance = json.loads((here / 'review/PROVENANCE.json').read_text())
    if (hashlib.sha256((here / 'DESIGN_FROZEN.json').read_bytes()).hexdigest() != sufficient['design_sha256']
            or provenance['annual_lock_sha256'] != sufficient['annual_lock_sha256']
            or provenance['diagnostics_sha256'] != sufficient['diagnostics_sha256']):
        raise ValueError('sufficient-statistics provenance mismatch')
    room_rows = json.loads((here / 'review/tables/routing_room.json').read_text())
    matching_rows = json.loads((here / 'review/tables/trade_matching.json').read_text())
    print(json.dumps(verify(sufficient, room_rows, matching_rows), sort_keys=True))
