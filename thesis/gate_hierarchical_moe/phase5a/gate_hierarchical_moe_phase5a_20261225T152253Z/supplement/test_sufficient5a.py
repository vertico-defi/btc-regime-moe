"""Small deterministic tests of the supplementary independent reducers."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'phase5a_runner/src'))
import numpy as np
import build_sufficient5a as builder
import offline_aggregate5a as independent
import reachability5a
import trade_diagnostics5a


def test_room():
    rng = np.random.default_rng(42)
    P = rng.uniform(.40, .60, size=(100, 4))
    P[0] = [.45, .46, .48, .50]
    P[1] = [.45, .50, .50, .55]
    w0 = rng.dirichlet(np.ones(4), size=100)
    wh = rng.dirichlet(np.ones(4), size=100)
    b = rng.uniform(0, 1, size=100)
    b[:2] = .2
    primary = reachability5a.calculate(P, w0, wh, b)
    target = {'eligible': len(b), 'p20': int(primary['screen'].sum()),
              'reachable': int(primary['reachable'].sum()), 'both_sides': int(primary['both_sides'].sum()),
              'threshold_only': int(primary['threshold_only'].sum()), 'actual_changed': int(primary['changed'].sum())}
    target['changed_over_reachable'] = target['actual_changed'] / target['reachable'] if target['reachable'] else None
    assert independent.room(builder.histogram_room(P, w0, wh, b)) == target


def test_matching():
    t = np.arange(6, dtype=np.int64) * 60000
    dtype = [('index','i8'),('entry','i8'),('exit','i8'),('side','i1'),('reason','U8'),('ret','f8')]
    def account(indices, sides, calls):
        rows = np.array([(i, t[i] + 100, t[i] + 500, side, 'hit', .01)
                         for i, side in zip(indices, sides)], dtype=dtype)
        available = np.ones(6, dtype=bool); orders = np.zeros(6, dtype=bool); orders[indices] = True
        return {'trades': rows, 'available': available, 'calls': np.array(calls, dtype=np.int8),
                'orders': orders, 'position': np.zeros(6, dtype=np.int8),
                'pending': np.zeros(6, dtype=np.int8), 'scheduled': np.ones(6, dtype=bool)}
    left = account([0,1,2], [1,1,-1], [1,1,-1,0,0,0])
    right = account([0,1,3], [1,-1,1], [1,-1,0,1,0,0])
    expected = trade_diagnostics5a.compare(t, left, right)
    events, signals = builder.matching_histogram(left, right)
    assert independent.matching(events, signals) == expected


def test_rejects_bad_inputs():
    try:
        independent.room([[-1,1,1,1,1,1,1,1,1,1,0,0]])
    except ValueError:
        pass
    else:
        raise AssertionError('negative counts were accepted')
    try:
        independent.verify({'schema':'wrong'}, [], [])
    except ValueError:
        pass
    else:
        raise AssertionError('invalid schema was accepted')


if __name__ == '__main__':
    test_room(); test_matching(); test_rejects_bad_inputs()
    print('supplement synthetic reducer parity: PASS')
