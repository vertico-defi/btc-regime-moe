"""Frozen Phase 3D economics, paired moving-block inference and offline checking.

Inputs are six lossless *historical* economics.npz files. Each row of returns
holds all UTC dates of the year for one policy in policies() order. The extrema
columns are minimum wealth, maximum wealth, terminal wealth (each measured from
one), worst fine-grid drawdown as a positive fraction, and total turnover.
Verify input receipts independently before calling this module. The offline check
can reproduce tables from summaries, but cannot prove quote or ledger provenance.
"""
from __future__ import annotations

import argparse
import csv
import math
import os
import tempfile
from pathlib import Path

import numpy as np

YEARS = (2024, 2025)
SEEDS = (42, 43, 44)
DAYS = (366, 365)
ARMS = ("F", "A", "N")
CUTS = SCREENS = ("native", "p20", "value", "matched")
METRICS = ("gross_return", "sharpe", "max_drawdown", "daily_drawdown", "turnover")
BLOCK_DAYS = (7, 3, 14)
RNG_SEED = 20261219
DRAWS = 5000
ATOL = 2e-10


def policies() -> list[str]:
    return [f"{a}@{t}" for a in ARMS for t in CUTS]


def registry() -> dict[str, dict[str, int]]:
    """Signed terms. Applying a contrast to its own terms avoids 0 * NaN."""
    result = {}
    for a in ARMS:
        for t in ("matched", "native", "p20"):
            result[f"{a}@value-{a}@{t}"] = {f"{a}@value": 1, f"{a}@{t}": -1}
    for t in CUTS:
        for b in ("A","F"):
            result[f"N@{t}-{b}@{t}"] = {f"N@{t}": 1, f"{b}@{t}": -1}
    for b in ("A","F"):
        for t in ("native","matched"):
            key = f"(N@value-{b}@value)-(N@{t}-{b}@{t})"
            result[key] = {"N@value": 1, f"{b}@value": -1, f"N@{t}": -1, f"{b}@{t}": 1}
    if len(result) != 21 or len({frozenset(v.items()) for v in result.values()}) != 21:
        raise ValueError("invalid contrast registry")
    return result


def _cell(root, fold, seed):
    if fold not in (2, 3) or seed not in SEEDS:
        raise ValueError("unknown historical cell")
    return Path(root) / "cells" / f"fold{fold}_seed{seed}" / "economics.npz"


def _dates(year):
    start = np.datetime64(f"{year}-01-01")
    return (start + np.arange(DAYS[YEARS.index(year)])).astype("U10")


def _atomic(path, write):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
    try:
        write(name)
        with name.open("rb") as f:
            os.fsync(f.fileno())
        os.replace(name, path)
        fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        name.unlink(missing_ok=True)


def write_cell(root, fold, seed, returns, extrema):
    """Call only for complete reconciled year panels in policies() order."""
    path = _cell(root, fold, seed)
    year = YEARS[fold - 2]
    values = dict(returns=np.asarray(returns), extrema=np.asarray(extrema),
                  policies=np.asarray(policies()), year=year, seed=seed,
                  dates=_dates(year), valid=np.ones(np.shape(returns), dtype=bool))

    def put(name):
        with name.open("wb") as file:
            np.savez_compressed(file, **values)
        _read(name, year, seed)

    _atomic(path, put)
    return path


def _read(path, year, seed):
    with np.load(path, allow_pickle=False) as npz:
        fields = {"returns", "extrema", "policies", "year", "seed", "dates", "valid"}
        if len(set(npz.files)) != len(npz.files) or set(npz.files) != fields:
            raise ValueError(f"{path}: missing, extra or duplicated column")
        for key, expected in (("year", year), ("seed", seed), ("dates", _dates(year)),
                              ("policies", policies())):
            if not np.array_equal(npz[key], expected):
                raise ValueError(f"{path}: wrong {key}")
        r, ex, valid = npz["returns"], npz["extrema"], npz["valid"]
    shape = (12, DAYS[YEARS.index(year)])
    if (r.shape != shape or valid.shape != shape or valid.dtype != np.bool_
            or ex.shape != (12, 5) or not valid.all()):
        raise ValueError(f"{path}: incomplete or incorrectly keyed panel")
    if any(v.dtype != np.float64 or not np.isfinite(v).all() for v in (r, ex)):
        raise ValueError(f"{path}: require finite float64 economics")
    if (r <= -1).any():
        raise ValueError(f"{path}: insolvency requires separate review")
    low, high, end, dd, turn = ex.T
    wealth = np.cumprod(1 + r, axis=1)
    if not np.allclose(end, wealth[:, -1], rtol=0, atol=ATOL):
        raise ValueError(f"{path}: daily and terminal wealth disagree")
    if (np.any(low <= 0) or np.any(low > 1 + ATOL) or np.any(high < 1 - ATOL)
            or np.any(low > wealth.min(1) + ATOL) or np.any(high < wealth.max(1) - ATOL)
            or np.any(dd < 0) or np.any(dd >= 1)
            or np.any(dd > 1 - low / high + ATOL)
            or np.any(dd + ATOL < np.maximum(1 - low, 1 - end / high))
            or np.any(dd + ATOL < _daily_dd(r))):
        raise ValueError(f"{path}: inconsistent extrema or drawdown")
    if (np.any(turn < 0) or np.any(turn % 2 != 0)
            or np.any(r[turn == 0] != 0) or np.any(dd[turn == 0] != 0)
            or np.any(low[turn == 0] != 1) or np.any(high[turn == 0] != 1)):
        raise ValueError(f"{path}: invalid turnover or non-flat idle account")
    return r, ex


def _daily_dd(r):
    path = np.cumprod(1 + r, axis=-1)
    return (1 - path / np.maximum(1, np.maximum.accumulate(path, axis=-1))).max(-1)


def _sharpe(r):
    sd = r.std(axis=-1, ddof=1)
    # A nonzero constant can have nonzero floating-point sample SD.
    ok = (sd > 0) & (r.min(-1) != r.max(-1))
    return np.divide(math.sqrt(365) * r.mean(-1), sd, where=ok,
                     out=np.full(sd.shape, np.nan))


def _economics(paths, extrema, offline):
    """Return policy/seed/metric panel. Year-end wealth scales next year's extrema."""
    r = np.concatenate(paths, axis=-1)
    ext = np.stack(extrema)
    if offline:
        # Independent check: compare each annual low against all *earlier* peaks.
        scale = np.cumprod(np.concatenate([np.ones_like(ext[:1, ..., 2]),
                                           ext[:-1, ..., 2]], axis=0), axis=0)
        dd = ext[..., 3].max(0)
        for i in range(len(ext)):
            for j in range(i):
                dd = np.maximum(dd, 1 - scale[i]*ext[i, ..., 0] / (scale[j]*ext[j, ..., 1]))
        levels = np.exp(np.cumsum(np.log1p(r), axis=-1))
        running = np.maximum.accumulate(np.maximum(levels, 1.), axis=-1)
        daily_dd = ((running - levels) / running).max(-1)
        growth = np.expm1(np.log1p(r).sum(-1))
        mean = r.sum(-1) / r.shape[-1]
        dev = np.sqrt(np.sum((r-mean[..., None])**2, axis=-1) / (r.shape[-1]-1))
        sr = np.divide(mean, dev, where=(np.ptp(r, axis=-1) > 0) & (dev > 0),
                       out=np.full(mean.shape, np.nan)) * math.sqrt(365)
    else:
        capital = np.ones(r.shape[:-1])
        peak = capital.copy()
        dd = np.zeros_like(peak)
        for row in ext:
            dd = np.maximum(dd, np.maximum(row[..., 3], 1 - capital * row[..., 0] / peak))
            peak = np.maximum(peak, capital * row[..., 1])
            capital *= row[..., 2]
        growth = np.prod(1 + r, axis=-1) - 1
        sr, daily_dd = _sharpe(r), _daily_dd(r)
    return np.stack((growth, sr, dd, daily_dd, ext[..., 4].sum(0)), axis=-1)


def _paired(values, offline=False):
    """Map (..., policy, seed, metric) to (..., contrast, seed, metric)."""
    ix = {p: i for i, p in enumerate(policies())}
    def pick(key):
        return values[..., ix[key], :, :]

    pairs = []
    for name, terms in registry().items():
        if offline:
            # Parse the human-readable pair definitions, independently of signs.
            def difference(pair):
                a, b = pair.split("-")
                return pick(a) - pick(b)
            if name.startswith("("):
                x, y = name[1:-1].split(")-(")
                delta = difference(x) - difference(y)
            else:
                delta = difference(name)
        else:
            delta = sum(sign * pick(p) for p, sign in terms.items())
        pairs.append(delta)
    return np.stack(pairs, axis=-3)


def _indices(width, offline=False, batches=50):
    """Yield the exact common resampling map for one width in 100-draw batches."""
    rng = np.random.default_rng(RNG_SEED)
    for _ in range(batches):
        years = []
        offset = 0
        for n in DAYS:
            starts = rng.integers(0, n - width + 1, size=(100, math.ceil(n / width)))
            if offline:
                local = np.repeat(starts, width, axis=1)[:, :n] + np.arange(n) % width
            else:
                local = (starts[..., None] + np.arange(width)).reshape(100, -1)[:, :n]
            years.append(local + offset)
            offset += n
        yield np.concatenate(years, axis=1)


def _weighted_sharpe(flat, indices):
    """Evaluate integer date frequencies by two moments, with direct fallback."""
    n = flat.shape[-1]
    counts = np.asarray([np.bincount(idx, minlength=n) for idx in indices], dtype=float)
    means = counts @ flat.T / n
    second = counts @ np.square(flat).T
    ss = second - n * np.square(means)
    robust = ss > np.maximum(0., second * 1e-3)
    result = np.full(means.shape, np.nan)
    result[robust] = means[robust] * math.sqrt(365*(n-1)) / np.sqrt(ss[robust])
    # Zero second moment for a flat path implies undefined Sharpe. Recheck
    # near-constant samples directly in small chunks to avoid cancellation.
    ii, jj = np.nonzero((~robust) & (second > 0))
    for k in range(0, len(ii), 512):
        i, j = ii[k:k+512], jj[k:k+512]
        result[i, j] = _sharpe(flat[j[:, None], indices[i]])
    return result


def _bootstrap(r, width, offline=False, batches=50):
    flat = np.ascontiguousarray(r.reshape(-1, sum(DAYS)))
    samples = []
    for idx in _indices(width, offline, batches):
        if offline:
            # Direct gather and sample SD on all 731 observations per draw.
            # Four draws at a time avoids materializing a >100 MiB tensor.
            sr = np.concatenate([_sharpe(np.ascontiguousarray(flat[:, chunk])).T for chunk in np.split(idx, 25)])
        else:
            sr = _weighted_sharpe(flat, idx)
        per_seed = _paired(sr.reshape(100, 12, 3, 1), offline)[..., 0]
        samples.append(per_seed.mean(axis=-1))
    return np.concatenate(samples, axis=0)


def _intervals(r, linked, offline):
    point = _paired(linked, offline)[..., 1].mean(-1)
    records = []
    for width in BLOCK_DAYS:
        draws = _bootstrap(r, width, offline)
        if draws.shape != (DRAWS, 21):
            raise ValueError("incomplete bootstrap")
        for name, estimate, values in zip(registry(), point, draws.T, strict=True):
            finite = values[np.isfinite(values)]
            n = len(finite)
            if n:
                lo, hi = np.quantile(finite, [0.025, 0.975], method="linear")
            else:
                lo, hi = np.nan, np.nan
            records.append(dict(contrast=name, block_days=width, estimate=estimate,
                                lo=lo, hi=hi, valid=n, undefined=DRAWS-n,
                                conditional=int(0 < n < DRAWS), defined_fraction=n/DRAWS))
    return records


def _tables(paths, extrema, offline):
    result = {"annual": [], "linked": [], "seed_summary": [], "sensitivity": []}
    periods = [(str(y), [k]) for k, y in enumerate(YEARS)]
    periods += [("linked", [0, 1])]
    for period, used in periods:
        values = _economics([paths[i] for i in used], [extrema[i] for i in used], offline)
        for p, row in zip(policies(), values, strict=True):
            target = "annual" if len(used) == 1 else "linked"
            for seed, metrics in zip(SEEDS, row, strict=True):
                key = {"year": int(period)} if len(used) == 1 else {}
                result[target].append(dict(**key, seed=seed, policy=p, **dict(zip(METRICS, metrics))))
            stats = {"period": period, "policy": p}
            for m, seed_values in zip(METRICS, row.T, strict=True):
                stats[m+"_mean"] = seed_values.mean()
                stats[m+"_sd"] = seed_values.std(ddof=1)
            result["seed_summary"].append(stats)
        for name, paired in zip(registry(), _paired(values, offline), strict=True):
            for seed, metrics in zip(SEEDS, paired, strict=True):
                result["sensitivity"].append(dict(period=period, contrast=name, seed=seed,
                                                   **dict(zip(METRICS, metrics))))
    result["contrasts"] = _intervals(np.concatenate(paths, axis=-1), values, offline)
    return result


def _save_csv(path, rows):
    def write(name):
        with name.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    _atomic(path, write)


def _verify_csv(path, rows):
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != list(rows[0]):
            raise ValueError(f"{path}: column mismatch")
        for n, (record, expected) in enumerate(zip(reader, rows, strict=True), 2):
            if None in record or None in record.values():
                raise ValueError(f"{path}:{n}: malformed row")
            for key, wanted in expected.items():
                got = record[key]
                if isinstance(wanted, (np.floating, float)) and key != "turnover":
                    ok = ((got == "nan" and math.isnan(wanted)) or
                          (math.isfinite(wanted) and abs(float(got)-wanted) <= ATOL))
                else:
                    ok = got == str(wanted)
                if not ok:
                    raise ValueError(f"{path}:{n}: {key} mismatch ({got} vs {wanted})")


def summarize(root: Path, verify=False):
    """Write all five tables, or independently recompute and compare in read-only mode."""
    paths, extrema = [], []
    for fold, year in enumerate(YEARS, 2):
        cells = [_read(_cell(root, fold, seed), year, seed) for seed in SEEDS]
        paths.append(np.stack([v[0] for v in cells], axis=1))
        extrema.append(np.stack([v[1] for v in cells], axis=1))
    tables = _tables(paths, extrema, verify)
    counts = {name: len(rows) for name, rows in tables.items()}
    if counts != dict(annual=72, linked=36, seed_summary=36, sensitivity=189, contrasts=63):
        raise ValueError(f"incomplete statistics registry {counts}")
    for name, rows in tables.items():
        path = Path(root) / "review" / "tables" / (name + ".csv")
        (_verify_csv if verify else _save_csv)(path, rows)
    return dict(counts, daily_rows=sum(p.size for p in paths), point_contrasts=len(registry()))


# Phase 3C, authenticated exclude_2023 rows, in METRICS order.
# These linked anchors are additional checks, not inputs to account calculations.
ANCHORS = {
    "F@native": (0.1473117990378052, 0.3570230211339053, 0.38889331273811995, 0.36880207039896273, 42504.0),
    "F@p20": (0.23274086735337937, 0.54888477538, 0.24050288848856352, 0.20810558454583536, 18634.666666666668),
    "A@native": (0.12737194337741742, 0.3317782823475988, 0.3599852578928085, 0.3394085848293555, 42462.666666666664),
    "A@p20": (0.2127366963306283, 0.5221141265919537, 0.2324975956948033, 0.19050439156215807, 18600.666666666668),
    "N@native": (0.1744685644378087, 0.39389173721736565, 0.36945863462422307, 0.3481246195191698, 42512.666666666664),
    "N@p20": (0.2857654840516371, 0.6506876183970425, 0.22183412501740862, 0.19512744937904272, 18640.666666666668),
}


def check_native(output):
    """Check all six pre-existing benchmarks on the linked 2024-2025 calendar."""
    with (Path(output) / "linked.csv").open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    for name, anchor in ANCHORS.items():
        subset = [r for r in rows if r["policy"] == name]
        if sorted(int(r["seed"]) for r in subset) != list(SEEDS):
            raise ValueError(f"incomplete native seed set {name}")
        observed = np.mean([[float(r[m]) for m in METRICS] for r in subset],axis=0)
        if not np.allclose(observed,anchor,rtol=0,atol=ATOL):
            raise ValueError(f"control {name} differs from Phase 3C linked anchors")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    checks = summarize(args.root, verify=True)
    check_native(args.root / 'review' / 'tables')
    print(checks)
