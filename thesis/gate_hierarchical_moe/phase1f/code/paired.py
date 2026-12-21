"""Recompute Phase 1F linked Sharpe contrasts from the compact daily file.

Usage: python paired.py daily_returns.csv.gz check/
For Phase 1E original cells alone add --partial. The legacy 1E CSV with
mode labels is accepted in that case. No models or grid data are needed.

B0 and B1 change breakout calibration while direction is raw and calibrated,
respectively. D0 and D1 change direction at fixed raw and calibrated breakout.
All changes are calibrated minus raw. All intervals are exploratory, paired
and pointwise. Missing Sharpe from a constant path propagates through the
affected differences. Seeds are never silently dropped.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

SEEDS = (42, 43, 44)
ARMS = ("P2", "Q", "QD")
CONTRASTS = ("P2-Q", "QD-Q", "P2-QD")
FULL = ("00", "10", "01", "11")
OLD = ("00", "11")
YEARS = (2023, 2024, 2025)
WIDTHS = (7, 3, 14)
REFERENCE = {
    # Full-precision archived 1E daily calculation, also checked to six decimals in the protocol.
    "P2-Q": (0.704626578480812, -0.0762402242519044, 1.71173807596315),
    "QD-Q": (0.521680514563621, 0.0807996124404721, 1.03519254958842),
    "P2-QD": (0.182946063917191, -0.622960100515965, 1.1292616493715),
}


def _arrays(daily, cells):
    required = ["day", "fold", "cell", "seed", "arm", "return",
                "quote_start_valid", "quote_end_valid"]
    df = daily[required].copy()
    if df.isna().any().any():
        raise ValueError("Missing daily values")
    if set(df.cell) != set(cells) or set(df.seed) != set(SEEDS) or set(df.arm) != set(ARMS):
        raise ValueError("Wrong cell, seed or arm. Read cell IDs as strings.")
    keys = ["cell", "seed", "arm"]
    if df.duplicated(keys + ["day"]).any():
        raise ValueError("Nonunique daily rows")
    expected = pd.MultiIndex.from_product([cells, SEEDS, ARMS], names=keys)
    if set(df.fold) != {1, 2, 3}:
        raise ValueError("Unexpected fold")
    parts = []
    for fold, year in enumerate(YEARS, 1):
        block = df.loc[df.fold == fold]
        first = int(np.datetime64(f"{year}-01-01", "D").astype(int))
        days = np.arange(first, first + (366 if year == 2024 else 365))
        if len(block) != len(days) * len(expected) or not np.array_equal(
                np.sort(block.day.unique()), days):
            raise ValueError(f"Incorrect day coverage in fold {fold}")
        for flag in ["quote_start_valid", "quote_end_valid"]:
            if (not block[flag].isin((True, False)).all()
                    or block.groupby("day")[flag].nunique().max() != 1):
                raise ValueError(f"Quote flags differ on common dates in fold {fold}")
        flags = block.drop_duplicates("day").sort_values("day")
        if not np.array_equal(flags.quote_end_valid.to_numpy()[:-1],
                              flags.quote_start_valid.to_numpy()[1:]):
            raise ValueError(f"Inconsistent quote flags within fold {fold}")
        matrix = block.pivot(index="day", columns=keys, values="return")
        r = matrix.reindex(index=days, columns=expected).to_numpy(dtype=np.float64)
        if not np.isfinite(r).all() or np.any(r <= -1):
            raise ValueError(f"Missing, nonfinite or insolvent daily return in fold {fold}")
        parts.append(np.ascontiguousarray(r.reshape(len(days), len(cells), 3, 3)))
    return parts


def _sharpe(r):
    # The final three axes are cell, seed, arm. Days immediately precede them.
    scale = np.std(r, axis=-4, ddof=1)
    mean = np.mean(r, axis=-4)
    usable = (scale > 0) & (np.ptp(r, axis=-4) > 0)
    return np.divide(np.sqrt(365) * mean, scale,
                     out=np.full_like(mean, np.nan), where=usable)


def _identity(a, b):
    # An identity with an undefined constituent is itself untestable in that draw.
    ok = np.isfinite(a) & np.isfinite(b)
    np.testing.assert_allclose(a[ok], b[ok], atol=1e-12, rtol=1e-12)


def decompose(s, cells):
    """Map (..., cell, seed, arm) Sharpes to (..., seed, contrast) arrays per effect."""
    cells = tuple(cells)
    s = np.asarray(s, dtype=np.float64)
    if (len(cells) != len(set(cells)) or set(cells) not in (set(OLD), set(FULL))
            or s.shape[-3:] != (len(cells), 3, 3)):
        raise ValueError("Expected complete cell, seed and arm axes")
    p2, q, qd = np.moveaxis(s, -1, 0)
    values = np.stack((p2 - q, qd - q, p2 - qd), axis=-1)
    effects = {"S" + c: values[..., i, :, :] for i, c in enumerate(cells)}
    v00, v11 = effects["S00"], effects["S11"]
    effects["total"] = v11 - v00
    if "S10" in effects:
        v10, v01 = effects["S10"], effects["S01"]
        effects["B0"], effects["B1"] = v10 - v00, v11 - v01
        effects["D0"], effects["D1"] = v01 - v00, v11 - v10
        effects["interaction"] = v11 - v10 - v01 + v00
        effects["B_mean"] = (effects["B0"] + effects["B1"]) / 2
        effects["D_mean"] = (effects["D0"] + effects["D1"]) / 2
        _identity(effects["total"], effects["B0"] + effects["D0"] + effects["interaction"])
        _identity(effects["total"], effects["B_mean"] + effects["D_mean"])
        _identity(effects["interaction"], effects["B1"] - effects["B0"])
        _identity(effects["interaction"], effects["D1"] - effects["D0"])
    for v in effects.values():
        _identity(v[..., 0], v[..., 2] + v[..., 1])
    return effects


def _bootstrap(r, lengths, cells, width):
    rng = np.random.default_rng(20261219)
    collected = {}
    for batch in range(50):
        pieces = []
        offset = 0
        for n in lengths:
            starts = rng.integers(0, n - width + 1, size=(100, (n + width - 1) // width))
            index = (starts[:, :, None] + np.arange(width)).reshape(100, -1)[:, :n]
            pieces.append(offset + index)
            offset += n
        indices = np.concatenate(pieces, axis=1)
        # Keep the original draw order. Only split the deterministic arithmetic
        # into smaller chunks to bound working memory on shared machines.
        for start in range(0, 100, 10):
            draw = _sharpe(r[indices[start:start + 10]])
            for name, effect in decompose(draw, cells).items():
                collected.setdefault(name, []).append(effect.mean(axis=-2))
    return {name: np.concatenate(chunks) for name, chunks in collected.items()}


def _breakdown(points, period):
    for name, values in points.items():
        avg = values.mean(axis=0)
        for k, contrast in enumerate(CONTRASTS):
            for i, seed in enumerate(SEEDS):
                yield dict(period=period, seed=str(seed), contrast=contrast, effect=name,
                           estimate=values[i, k])
            yield dict(period=period, seed="mean", contrast=contrast, effect=name, estimate=avg[k])


def compute(daily, outdir, partial=False):
    """Write paired.csv and paired_seed_year.csv. Return the paired table."""
    cells = OLD if partial else FULL
    years = _arrays(daily, cells)
    linked = np.concatenate(years)
    points = decompose(_sharpe(linked), cells)
    detail = list(_breakdown(points, "linked"))
    for year, r in zip(YEARS, years):
        detail.extend(_breakdown(decompose(_sharpe(r), cells), str(year)))
    summary = []
    for width in WIDTHS:
        draws = _bootstrap(linked, [len(y) for y in years], cells, width)
        for effect, estimates in points.items():
            for k, contrast in enumerate(CONTRASTS):
                vals = draws[effect][:, k]
                valid = vals[np.isfinite(vals)]
                lo, hi = np.quantile(valid, [.025, .975]) if len(valid) else (np.nan, np.nan)
                estimate = estimates[:, k].mean()
                if width == 7 and effect == "total":
                    np.testing.assert_allclose([estimate, lo, hi], REFERENCE[contrast],
                                               atol=1e-10, rtol=0,
                                               err_msg=f"Frozen 1E reference mismatch in {contrast}")
                summary.append(dict(contrast=contrast, effect=effect, block_days=width,
                                    estimate=estimate, lower=lo, upper=hi, valid_draws=len(valid),
                                    undefined_draws=len(vals) - len(valid)))
    paired = pd.DataFrame(summary)
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    paired.to_csv(outdir / "paired.csv", index=False, float_format="%.17g")
    pd.DataFrame(detail).to_csv(outdir / "paired_seed_year.csv", index=False, float_format="%.17g")
    return paired


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("daily", type=Path)
    parser.add_argument("outdir", type=Path)
    parser.add_argument("--partial", action="store_true", help="Phase 1E original cells only")
    args = parser.parse_args()
    daily = pd.read_csv(args.daily, dtype={"cell": str}, float_precision="round_trip")
    if args.partial and "cell" not in daily and "mode" in daily:
        daily = daily.loc[daily.arm.isin(ARMS)].copy()
        daily["cell"] = daily["mode"].map({"raw": "00", "calibrated": "11"})
    results = compute(daily, args.outdir, partial=args.partial)
    print(results.loc[results.block_days == 7].to_string(index=False))


if __name__ == "__main__":
    main()
