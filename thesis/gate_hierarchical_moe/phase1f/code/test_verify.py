"""Synthetic account fixtures only. No data caches, checkpoints or network."""
import copy
import time
import unittest
import numpy as np
from simulator import replay
from engine import clean, enrich
from verify import DAY, verify_account

START = 19358 * DAY


def _fixture(grid, signals, decimal=None, prefix=False):
    """Use the exact production simulator and record layout, then audit separately."""
    offset = np.array([a for a, b, d in signals], dtype=np.int64)
    t = (START + offset) * 100
    b = np.array([b for a, b, d in signals], float)
    d = np.array([d for a, b, d in signals], float)
    g = (np.arange(len(t)) % 5).astype(np.int8)
    means = {int(s // 100): (x, y) for s, x, y in zip(t, b, d)}
    until = START + len(grid)
    guard = until + (DAY if prefix else 0)
    r = replay(grid, means, .1, start_slot=START, grid_origin_ms=0,
               decimal_direction=decimal, guard_end_slot=guard)
    account, trace = enrich(r, t, b, d, g, grid, .1, 100 * START, 100 * until,
                            100 * guard, 1, 42, '01', 'Q', prefix, time.monotonic())
    return clean(account), trace


def _scenario():
    grid = np.full(DAY, 100.)
    grid[599] = 100.9
    grid[600] = 101.2
    grid[1800] = 99.
    grid[1801:1804] = np.nan
    grid[1804] = 98.
    grid[2401] = np.nan
    grid[3900] = 100.4
    grid[9002] = 100.2
    grid[9602:9604] = [99., 98.5]
    signals = [(0, .1, .55), (600, 1., .45), (1200, 1., .45), (1800, 1., .55),
               (2400, .1, .45), (3000, 1., .45), (3600, 1., .55), (9600, .1, .45),
               (10200, 0., .9), (10800, .8, .5), (DAY - 600, .1, .45)]
    return (*_fixture(grid, signals), grid)


class IndependentVerification(unittest.TestCase):
    def test_roundtrip(self):
        r, tr, grid = _scenario()
        checked = verify_account(r, tr, grid, .1, None)
        self.assertEqual((checked['orders'], checked['trades'], checked['gap_recoveries'],
                          checked['cancellations']), (5, 4, 1, 1))
        self.assertEqual([x['reason'] for x in r['trades']], ['hit', 'gap', 'timeout', 'hit'])
        self.assertEqual(tr['order'].tolist(),
                         [True, False, True, False, True, True, False, True, False, False, False])
        self.assertTrue(tr['position'][6] == -1)
        # 1E stores its annual guard implicitly and has no guard_end key.
        r.pop('guard_end', None)
        verify_account(r, tr, grid, .1, None)

    def test_ledger_and_trace_corruption(self):
        r, tr, grid = _scenario()
        for field in ('turnover', 'equity', 'minimum_equity', 'maximum_equity',
                      'maximum_drawdown', 'ledger_equity', 'gross_compounded'):
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify_account({**r, field:r[field] + .1}, tr, grid, .1, None)
        for key in ('entry_price', 'entry_slot', 'side', 'exit_price', 'exit_slot', 'pnl',
                    'return', 'entry_equity', 'unmarked_slots'):
            bad = copy.deepcopy(r)
            bad['trades'][0][key] += 1
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify_account(bad, tr, grid, .1, None)
        for name in ('position', 'pending', 'order', 'flat_opportunity', 'scheduled',
                     'timestamp', 'group', 'equity'):
            data = copy.deepcopy(tr)
            data[name][0] = 1 - int(data[name][0])
            with self.subTest(name=name), self.assertRaises(ValueError):
                verify_account(r, data, grid, .1, None)
        bad = copy.deepcopy(r)
        bad['group_stats'][0]['exits']['hit']['additive_trade_log_return'] += .01
        with self.assertRaises(ValueError):
            verify_account(bad, tr, grid, .1, None)
        grid[400] = 101.
        with self.assertRaisesRegex(ValueError, 'latency'):
            verify_account(r, tr, grid, .1, None)

    def test_missing_cash_and_new_account(self):
        grid = np.full(2 * DAY, 100.)
        grid[DAY] = np.nan
        r, tr = _fixture(grid, [(0, .09, 1.)])
        c = verify_account(r, tr, grid, .1, None)
        self.assertEqual((c['cash_valuations'], c['trades'], r['equity']), (2, 0, 1.))
        r['daily_returns'][0]['return'] = .003
        with self.assertRaises(ValueError):
            verify_account(r, tr, grid, .1, None)

    def test_overnight_and_unresolved_mark(self):
        grid = np.full(2 * DAY, 100.)
        grid[DAY - 1:DAY + 2] = [100.2, 101., 102.]
        signals = [(DAY - 600, .1, .55)]
        r, tr = _fixture(grid, signals)
        verify_account(r, tr, grid, .1, None)
        self.assertAlmostEqual(r['daily_returns'][0]['return'], .01)
        self.assertAlmostEqual(r['daily_returns'][1]['return'], 102/101 - 1)
        grid[DAY] = np.nan
        with self.assertRaisesRegex(RuntimeError, 'unpriced open position'):
            _fixture(grid, signals)

    def test_decimal_and_final_slot(self):
        grid = np.full(DAY, 100.)
        grid[6001:6003] = [100.5, 101.]
        calls = []
        def threshold(a, b):
            calls.append((a, b))
            return 1
        r, tr = _fixture(grid, [(0, .1, .55)], threshold)
        c = verify_account(r, tr, grid, .1, threshold)
        self.assertEqual(c['decimal_checks'], 1)
        self.assertEqual(r['trades'][0]['reason'], 'hit')
        self.assertEqual(calls, [((START + 1) * 100, (START + 6001) * 100)] * 2)
        with self.assertRaisesRegex(ValueError, 'reason'):
            verify_account(r, tr, grid, .1, lambda a, b:0)

    def test_pilot_uses_annual_guard(self):
        grid = np.full(DAY, 100.)
        grid[DAY - 598:DAY - 596] = [99., 98.]
        r, tr = _fixture(grid, [(DAY - 600, .1, .45)], prefix=True)
        self.assertEqual(verify_account(r, tr, grid, .1, None)['trades'], 1)
        with self.assertRaisesRegex(ValueError, 'calendar guard'):
            verify_account({**r, 'guard_end':r['end']}, tr, grid, .1, None)


if __name__ == '__main__':
    unittest.main()
