"""Small post-replay fixtures only. No account reading, price data or fitting."""
import csv
from pathlib import Path
import tempfile
import unittest

import numpy as np

import diagnostics3c as d


def fixture():
    b = np.array([0, .1, .2, .3, .4, .5, .6, .7, .8, 1, .55])
    n = len(b)
    t = 1672531200000 + np.arange(n) * 60000
    y = np.array([0, 1, 0, 2, 1, -1, 2, 0, 2, 1, 1])
    h = np.zeros((n, 5))
    h[::2, 4] = 1
    banks = {'P': np.array([[.50] * 4, [.45, .55, .50, .50], [.53] * 4,
                            [.51, .55, .51, .51], [.46, .54, .48, .52],
                            [.70] * 4, [.35] * 4, [.50] * 4, [.40] * 4,
                            [.56] * 4, [.60] * 4]),
             'P_Aj': np.full((n, 4), .60), 'P_Nj': np.full((n, 4), .40)}
    weights = {'N': np.tile([0., 1., 0., 0.], (n, 1)),
               'A': np.tile([1., 0., 0., 0.], (n, 1)),
               'Nj': np.full((n, 4), .25), 'Aj': np.full((n, 4), .25)}
    ps = {arm: (banks[name] * weights.get(arm, .25)).sum(axis=1)
          for arm, name in d.BANK.items()}
    ps['S'] = np.full(n, .5)
    native = .1
    calendar = np.arange(n) < n - 1
    flat, fills, returns, timeout = {}, {}, {}, {}
    for arm, p in ps.items():
        for code, threshold in {'native': native, **d.FIXED}.items():
            if arm not in d.CORE and code != 'native':
                continue
            key = arm + '@' + code
            flat[key] = np.arange(n) != 3
            f = calendar & (b >= threshold) & (d._call(p) != 0) & flat[key]
            f[8] = False  # missing fill quote
            fills[key] = f
            returns[key] = np.where(f, .001, np.nan)
            timeout[key] = f & (y == 0)
    return dict(t=t, B=b, h=h, banks=banks, weights=weights, ps=ps,
                calendar=calendar, native=native, labels=y,
                strata={'volatility_tertile': np.arange(n) % 2,
                        **{f'h{j}_tertile': np.arange(n) % 3 for j in range(3)}}, availability=flat,
                filled=fills, trade_returns=returns, timeouts=timeout)


def read(path, table, **filters):
    with (Path(path) / (table + '.csv')).open(encoding='utf8') as f:
        return [r for r in csv.DictReader(f) if all(r[k] == str(v) for k, v in filters.items())]


class DiagnosticsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name)
        cls.tables = d.analyze(cls.path, **fixture())

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def row(self, table, **kw):
        items = read(self.path, table, **kw)
        self.assertEqual(len(items), 1)
        return items[0]

    def test_compact_evidence_checker(self):
        import shutil
        result = d.verify_tables(self.path)
        self.assertEqual(result['checked_rows']['funnel'], 44)
        with tempfile.TemporaryDirectory() as tmp:
            for src in self.path.glob('*.csv'):
                shutil.copyfile(src, Path(tmp) / src.name)
            path = Path(tmp) / 'routing.csv'
            rows = read(tmp, 'routing')
            rows[0]['actual_change'] = '999'
            with path.open('w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, 'feasibility'):
                d.verify_tables(tmp)

    def test_historical_schema_and_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / 'a', Path(tmp) / 'b'
            a.mkdir()
            b.mkdir()
            for (phase, name), entries in d._prior_targets(self.path).items():
                keys = {'diversity': ['bank','subset','expert_left','expert_right'],
                        'context': ['arm','context','level'], 'routing': ['arm','subset','expert'],
                        'forecast_scores': ['arm','subset']}[name]
                rows = []
                for key, fields in entries.items():
                    r = dict(fold=1, seed=42, year=2023, period='E', mode='raw',
                             **dict(zip(keys,key)), **fields)
                    if phase == 'a' and name in ('diversity', 'context'):
                        del r[keys[0]]
                    rows.append(r)
                with (Path(tmp) / phase / (name + '.csv')).open('w', newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                    writer.writeheader()
                    writer.writerows(rows)
            result = d.compare_prior(self.path, 1, 42, a, b)
            self.assertEqual(sum(result['checked_rows'].values()), 180)
            src = a / 'diversity.csv'
            lines = src.read_text().splitlines()
            src.write_text('\n'.join(lines[:-1]) + '\n')
            with self.assertRaisesRegex(ValueError, 'missing a/diversity'):
                d.compare_prior(self.path, 1, 42, a, b)

    def test_population_and_fills(self):
        self.assertEqual(len(read(self.path, 'funnel')), 44)
        r = self.row('funnel', policy='N@native')
        for k, v in dict(eligible=11, calendar=10, breakout=9, directional=6, available=5,
                         blocked=1, orders=5, fills=4, cancellations=1, favorable=3,
                         adverse=0, neither=0, censored=1).items():
            self.assertEqual(int(r[k]), v, k)
        self.assertAlmostEqual(float(r['log_growth']), 4 * np.log1p(.001))
        r = self.row('funnel', policy='S@native')
        self.assertEqual((r['fills'], r['mean_b'], r['hit_rate']), ('0', '', ''))

    def test_diversity_vs_weight_change(self):
        a = self.row('routing', arm='N', population='breakout')
        self.assertEqual((a['feasible'], a['actual_change'], a['opposite_possible']), ('2', '2', '1'))
        self.assertEqual(float(a['used_fraction']), 1)
        self.assertAlmostEqual(float(a['mean_tv']), .75)
        self.assertLessEqual(float(a['mean_movement']), float(a['mean_bound']) + 1e-12)
        a = self.row('routing', arm='N', population='available')
        self.assertEqual(a['feasible'], '1')
        r = self.row('pairs', bank='P', population='eligible', left='E1', right='E2')
        self.assertEqual((r['side_disagreement'], r['trade_vs_skip'], r['opposite']), ('2', '1', '1'))
        self.assertEqual(sum(int(r[k]) for k in ('both_wrong', 'only_left_wrong', 'only_right_wrong',
                                                'both_correct')), int(r['non_tie_hits']))
        self.assertEqual(self.row('pairs', bank='P_Aj', population='eligible',
                                  left='E1', right='E2')['correlation'], '')
        self.assertEqual(self.row('experts', bank='P', population='context', stratum='volatility_tertile',
                                  level='2', expert='E1')['hits'], '0')

    def test_uniform_bank_control(self):
        r = self.row('routing', arm='Nj', population='breakout')
        self.assertEqual((r['actual_change'], r['used_fraction']), ('0', ''))
        self.assertAlmostEqual(float(r['effective_experts']), 4.)
        w = read(self.path, 'weights', arm='Nj', population='calendar')
        self.assertEqual([float(k['fractional_max_utilisation']) for k in w], [.25] * 4)
        delta = self.row('decomposition', population='calendar', term='total')
        self.assertAlmostEqual(float(delta['mean']), -.20)
        v = read(self.path, 'votes', population='calendar', bank='P_Nj')
        self.assertEqual(sum(int(k['n']) for k in v), 10)
        self.assertTrue(all(k['votes'] == '0' for k in v))

    def test_exact_breakout_and_bins(self):
        self.assertEqual(len(read(self.path, 'breakout')), 7)
        b = self.row('breakout', threshold_id='p10')
        self.assertEqual((b['observed'], b['passes'], b['hits']), ('9', '8', '6'))
        bins = read(self.path, 'bins', arm='N', population='eligible')
        self.assertEqual([int(x['n']) for x in bins], [1] * 8 + [2])
        self.assertEqual(bins[5]['observed'], '0')
        self.assertEqual(bins[5]['mean_b'], '')
        self.assertEqual(bins[5]['filled'], '1')
        self.assertEqual(bins[8]['filled'], '1')
        self.assertAlmostEqual(float(bins[8]['mean_return_bps']), 10)
        r = self.row('scores', arm='S', population='calendar')
        self.assertEqual((r['ties'], r['hits'], r['accuracy']), ('6', '6', ''))
        self.assertAlmostEqual(float(r['direction_log_loss']), np.log(2.))
        y = fixture()['labels'][:10]
        b = fixture()['B'][:10]
        joint = np.column_stack((1-b, b/2, b/2))[y >= 0]
        self.assertAlmostEqual(float(r['joint_brier']),
                               ((joint - np.eye(3)[y[y >= 0]])**2).sum(axis=1).mean())

    def test_pair_call_counts(self):
        r = self.row('call_tables', left='N', right='A', population='both_available')
        self.assertEqual((r['n'], r['long_short'], r['opposite_fills']), ('8', '1', '1'))
        self.assertEqual((r['matched'], r['union']), ('3', '5'))
        self.assertAlmostEqual(float(r['jaccard']), .6)

    def test_labels_cannot_change_orders(self):
        data = fixture()
        data['labels'][:] = -1
        with tempfile.TemporaryDirectory() as tmp:
            d.analyze(Path(tmp), **data)
            self.assertEqual(d.verify_tables(tmp)['status'], 'pass')
            for table in ('call_tables', 'votes', 'weights'):
                self.assertEqual(read(tmp, table), read(self.path, table))
            for altered, original in zip(read(tmp, 'funnel'), read(self.path, 'funnel')):
                for field in ('eligible', 'breakout', 'directional', 'orders', 'fills', 'log_growth'):
                    self.assertEqual(altered[field], original[field])

    def test_malformed_streams_fail_closed(self):
        def mutate(data, case):
            if case == 'clock':
                data['t'][1] = data['t'][0]
            elif case == 'boundary':
                data['t'][-1] = d.END_MS
            elif case == 'outcome':
                data['labels'][0] = 3
            elif case == 'arm':
                data['ps']['Aj_eq'] = data['ps']['Nj_eq']
            elif case == 'weight':
                data['weights']['N'][0, 1] = .9
            elif case == 'bad_fill':
                data['filled']['N@native'][0] = True
            elif case == 'missing_policy':
                del data['filled']['F@p50']
            elif case == 'ties':
                data['ps']['N'][1] = np.nextafter(.55, 0)
        for case in ('clock', 'boundary', 'outcome', 'arm', 'weight', 'bad_fill',
                     'missing_policy', 'ties'):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                data = fixture()
                mutate(data, case)
                with self.assertRaises(ValueError):
                    d.analyze(Path(tmp), **data)
                self.assertEqual(list(Path(tmp).glob('*.csv')), [])


if __name__ == "__main__":
    unittest.main()
