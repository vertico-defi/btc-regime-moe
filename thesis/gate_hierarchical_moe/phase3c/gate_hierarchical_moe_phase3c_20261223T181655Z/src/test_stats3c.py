"""Synthetic, offline Phase 3C statistic checks. No external files required."""
import csv
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

import stats3c as s


def panel(year, seed):
    n = s.DAYS[s.YEARS.index(year)]
    r = np.random.default_rng(year * 100 + seed).normal(0, .003, (44, n))
    r[0] = 0.0
    r[1, 1:] = 0.0
    r[2] = .0002
    r[7] = r[14]
    path = np.cumprod(1 + r, axis=1)
    lo, hi = np.minimum(1, path.min(1)), np.maximum(1, path.max(1))
    dd = (1-path / np.maximum.accumulate(np.maximum(1, path), axis=1)).max(1)
    turn = 2*np.count_nonzero(r, axis=1)
    return r, np.column_stack((lo, hi, path[:, -1], dd, turn))


def write_panels(root):
    for fold, year in enumerate(s.YEARS, 1):
        for seed in s.SEEDS:
            s.write_cell(root, fold, seed, *panel(year, seed))


class Stats3CTest(unittest.TestCase):
    def test_exact_contrast_registry(self):
        names = s.policies()
        self.assertEqual(len(set(names)), 44)
        self.assertEqual(names[14], "N@native")
        self.assertEqual(names[-2:], ["Aj_eq@native", "Nj_eq@native"])
        registry = s.registry()
        self.assertEqual(len(registry), 78)
        self.assertEqual(registry["(N@p20-A@p20)-(N@native-A@native)"],
                         {"N@p20": 1, "A@p20": -1, "N@native": -1, "A@native": 1})
        values = np.random.default_rng(42).normal(size=(3, 44, 3, 5))
        expected = s._paired(values, True)
        np.testing.assert_allclose(s._paired(values), expected, atol=1e-14)
        values[:, 43, 0, :] = np.nan
        undefined = np.isnan(s._paired(values).mean(axis=-2))
        self.assertTrue(undefined[:, list(registry).index("Nj@native-Nj_eq@native"), :].all())
        self.assertEqual(int(undefined.sum()), 15)

    def test_calendar_and_nonwrapping_indices(self):
        self.assertEqual(s._dates(2024)[59], "2024-02-29")
        for width in (7, 3, 14):
            idx = next(s._indices(width))
            np.testing.assert_array_equal(idx, next(s._indices(width, True)))
            self.assertEqual(idx.shape, (100, 1096))
            for start, stop in ((0, 365), (365, 731), (731, 1096)):
                part = idx[:, start:stop]
                self.assertGreaterEqual(part.min(), start)
                self.assertLess(part.max(), stop)
                inner = np.arange(1, stop-start) % width != 0
                self.assertTrue((np.diff(part, axis=1)[:, inner] == 1).all())

    def test_undefined_sharpe_including_nonzero_constant(self):
        a = np.array([[0.] * 1096, [.001] * 1096, [0.] * 1095 + [.002]])
        result = s._sharpe(a)
        self.assertTrue(np.isnan(result[:2]).all())
        self.assertAlmostEqual(result[2], np.sqrt(365/1096))
        idx = next(s._indices(7))
        np.testing.assert_allclose(s._weighted_sharpe(a, idx), s._sharpe(a[:, idx]).T,
                                   equal_nan=True, atol=2e-10)

    def test_identical_arms_and_no_seed_omission(self):
        panel_data = np.random.default_rng(42).normal(0, .01, (44, 3, 1096))
        panel_data[7] = panel_data[14]
        panel_data[3, 0] = 0
        panel_data[10, 0, :] = .0001
        panel_data[10, 0, 0] += .0000001
        results = s._bootstrap(panel_data, 14, batches=1)
        names = list(s.registry())
        self.assertTrue((results[:, names.index("N@native-A@native")] == 0).all())
        self.assertTrue(np.isnan(results[:, names.index("F@p20-F@native")]).all())
        ref = s._bootstrap(panel_data, 14, True, batches=1)
        np.testing.assert_allclose(results, ref, rtol=0, atol=2e-10, equal_nan=True)

    def test_linked_path_retains_cross_year_peak_and_intraday_dd(self):
        # First year visits 2 then ends at 1.25. Second visits 0.75 of its start.
        # Both annual drawdowns are smaller than the linked 53.125% loss.
        a = np.array([[[1., -.375]]])
        b = np.array([[[-.25, 1.]]])
        ea = np.array([[[1., 2., 1.25, .375, 4]]])
        eb = np.array([[[.75, 1.5, 1.5, .25, 4]]])
        for offline in (False, True):
            values = s._economics([a, b], [ea, eb], offline)[0, 0]
            self.assertAlmostEqual(values[0], .875)
            self.assertAlmostEqual(values[2], 1 - 1.25*.75/2)
            self.assertAlmostEqual(values[3], values[2])
            self.assertEqual(values[4], 8)
            # Same marks at midnight, deeper loss intraday.
            eb[0, 0, [0, 3]] = [.5, .5]
            deeper = s._economics([a, b], [ea, eb], offline)[0, 0]
            self.assertAlmostEqual(deeper[2], 1 - 1.25*.5/2)
            self.assertGreater(deeper[2], deeper[3])
            eb[0, 0, [0, 3]] = [.75, .25]

    def test_invalid_calendar_and_unsupported_panel_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            r, ex = panel(2024, 42)
            with self.assertRaises(ValueError):
                s.write_cell(root, 1, 42, r, ex)
            file = s.write_cell(root, 2, 42, r, ex)
            with np.load(file, allow_pickle=False) as npz:
                content = dict(npz)
            for key, value in (("seed", 44), ("year", 2023), ("dates", content["dates"][::-1]),
                               ("valid", np.zeros(r.shape, dtype=bool)),
                               ("policies", ["F@native"]*44), ("returns", r.astype("f4")),
                               ("returns", r-.1)):
                with self.subTest(key=key):
                    np.savez(file, **{**content, key: value})
                    with self.assertRaises(ValueError):
                        s._read(file, 2024, 42)
            for column, value in ((0, 1.2), (1, .9), (2, 2), (3, .9), (4, 1)):
                new = ex.copy()
                new[3, column] = value
                with self.assertRaises(ValueError):
                    s.write_cell(root, 2, 42, r, new)
            with self.assertRaises(ValueError):
                s.write_cell(root, 4, 42, r, ex)

    def test_reduced_bootstrap_and_tamper_detection(self):
        # The production interface exposes no draw-count override. Limit *only*
        # this synthetic test fixture to one batch per width for fast repetition.
        original = s._bootstrap
        def short(panel_data, width, offline):
            return original(panel_data, width, offline, batches=1)
        with tempfile.TemporaryDirectory() as d, mock.patch.object(s, "_bootstrap", short), \
                mock.patch.object(s, "DRAWS", 100):
            root, out = Path(d), Path(d)/"tables"
            write_panels(root)
            n = s.summarize(root, out)
            self.assertEqual((n["annual"], n["linked"], n["daily_rows"], n["contrasts"]),
                             (396, 132, 144672, 234))
            self.assertEqual(s.summarize(root, out, True), n)
            with self.assertRaises(ValueError):
                s.check_native(out)
            file = out/"contrasts.csv"
            rows = list(csv.DictReader(io.StringIO(file.read_text())))
            self.assertEqual(len(rows), 234)
            self.assertTrue(any(int(row["conditional"]) for row in rows))
            self.assertTrue(any(row["lo"] == "nan" for row in rows))
            self.assertTrue(all(int(x["valid"])+int(x["undefined"]) == 100 for x in rows))
            rows[0]["undefined"] = "0"
            s._save_csv(file, rows)
            with self.assertRaises(ValueError):
                s.summarize(root, out, True)
            s._save_csv(file, rows[:-1])
            with self.assertRaises(ValueError):
                s._verify_csv(file, rows)


if __name__ == "__main__":
    unittest.main()
