"""Read-only checks on frozen probabilities, decision clocks and scoring data.

No model is loaded. Corrected market data have one CSV row per UTC minute.
The only scoring-facing function is labels_for, which cannot extend the clock.
"""
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from scipy.special import expit, logit

BASE = 1625097600000
START = 1672531200000
STOP = 1767225600000
STEP = 60_000
NROW = (STOP - BASE) // STEP
ARMS = ('P0', 'P1', 'P2', 'Q', 'QD')
# Phase 1B run manifest and Phase 1D CONFIG_FROZEN, verified separately.
DATA_HASH = {
    'features.csv': '9e0c21e07731e04d7cce35d684557920f71a6e4dc5c4609434004449d639580d',
    'phase0_corrected.csv': '8e98702db26f364985e5d0ac5999c1dd8ee40a229e95f95a7df61834184670d4',
}
D_NAME = 'gate_hierarchical_moe_phase1d_20261219T175034Z'
D_SHA = 'ff19e1e4fd78b9b089ec6e3d3ce82f103190b69bddaf8df0615705061e11231c'


def need(condition, reason):
    if not condition:
        raise ValueError('Phase 1F input check failed: ' + reason)


class Prefix(io.RawIOBase):
    """Stop at a physical row boundary, even in an appended CSV.

    Fetch at most as many bytes as there are remaining newlines. Since a
    newline uses at least one byte, no read can pass the required terminator.
    An unbuffered source also prevents the OS file object from reading ahead.
    """
    def __init__(self, source, lines):
        self.source = source
        self.left = lines
        self.sha = hashlib.sha256()
        self.size = 0

    def readable(self):
        return True

    def readinto(self, dest):
        if not self.left:
            return 0
        data = self.source.read(min(len(dest), self.left))
        self.left -= data.count(b'\n')
        self.size += len(data)
        self.sha.update(data)
        dest[:len(data)] = data
        return len(data)


def _csv(path, fields):
    with path.open('rb', buffering=0) as f:
        bounded = Prefix(f, NROW + 1)
        with io.BufferedReader(bounded, buffer_size=262144) as stream:
            df = pd.read_csv(stream, usecols=['decision_utc_ms', *fields])
        digest = bounded.sha.hexdigest()
        need(digest == DATA_HASH[path.name], 'frozen pre-2026 CSV digest ' + str(path))
    t = df.pop('decision_utc_ms').to_numpy()
    need(t.dtype == np.int64 and len(t) == NROW and t[0] == BASE and
         t[-1] == STOP - STEP and (np.diff(t) == STEP).all(), 'complete UTC clock ' + str(path))
    # Copy only the relevant minutes to keep the runtime memory bound modest.
    return df.iloc[(START-BASE)//STEP:].copy(), {'sha256': digest, 'bytes': bounded.size,
                                                'start_ms': BASE, 'exclusive_stop_ms': STOP}


def _columns(A):
    names = ('features.csv', 'phase0_corrected.csv')
    files = tuple(Path(A) / 'data' / n for n in names)
    stamps = tuple((f.stat().st_size, f.stat().st_mtime_ns) for f in files)
    return _load(files, stamps)


@lru_cache(maxsize=1)
def _load(files, stamps):
    v, vh = _csv(files[0], ['trend', 'z', 'log_vol'])
    d, dh = _csv(files[1], ['eligible_at_t', 'label_observed', 'outcome'])
    for k in ('eligible_at_t', 'label_observed'):
        need(d[k].isin([0, 1]).all(), k + ' must be Boolean or binary')
    T, Z, lv = (v[k].to_numpy(dtype=float) for k in ('trend', 'z', 'log_vol'))
    eligible = d.eligible_at_t.to_numpy(bool) & np.isfinite(T) & np.isfinite(Z) & np.isfinite(lv)
    observed = d.label_observed.to_numpy(bool)
    outcome = d.outcome.to_numpy()
    need(np.isin(outcome[eligible & observed], [0, 1, 2]).all(), 'observed outcome encoding')
    return T, Z, lv, eligible, outcome, observed, {files[0].name: vh, files[1].name: dh}


def labels_for(A: Path, timestamps: np.ndarray):
    """Read only for scoring, with no validity filtering on the supplied clock."""
    t = np.asarray(timestamps)
    need(t.ndim == 1 and t.dtype == np.int64 and t.size > 0 and
         (np.diff(t) > 0).all() and (t % STEP == 0).all() and START <= t[0] and t[-1] < STOP,
         'scoring UTC timestamps must be valid, increasing development minutes')
    i = (t - START) // STEP
    _, _, _, eligible, outcome, observed, _ = _columns(A)
    need(eligible[i].all(), 'scoring timestamp missing from eligible UTC clock')
    return outcome[i], observed[i]


def _pinned(path, config, suffix):
    found = [h for p, h in config['source_hashes'].items() if p.endswith('/' + suffix)]
    data = path.read_bytes()
    need(found == [hashlib.sha256(data).hexdigest()], 'frozen fingerprint ' + suffix)
    return data


def _gains(A, config, fold):
    member = 'phase1d_diagnostic_review.zip'
    path = A.parent / D_NAME / member
    raw = _pinned(path, config, D_NAME + '/' + member)
    need(hashlib.sha256(raw).hexdigest() == D_SHA, 'Phase 1D archive')
    with ZipFile(io.BytesIO(raw)) as z:
        cfg = json.loads(z.read('CONFIG_FROZEN.json'))
        need(cfg['thresholds'] == config['phase1d_cutoffs_and_thresholds']['thresholds'],
             'volatility cutoffs')
        need(all(any(k.endswith('/data/' + name) and v == sha for k, v in cfg['inputs'].items())
                 for name, sha in DATA_HASH.items()), 'CSV source identities')
        # Match the exact pandas parser used in Phase 1E prepare.py.
        table = pd.read_csv(io.BytesIO(z.read('results/coefficients.csv')))
    rows = table[table.fold == fold].set_index('model')
    need(rows.index.is_unique, 'coefficient keys')
    gains = {k: float(r.gain) for k, r in rows.iterrows() if pd.notna(r.gain)}
    need(all(gains[k] == 0 for k in ('trend_agree', 'trend_agree_low', 'trend_agree_high')),
         'non-neutral agreement gain')
    need(all(np.isfinite(v) and v >= 0 for v in gains.values()), 'frozen gains')
    return gains, float(cfg['thresholds'][str(fold)])


def _check_prob(a, shape, context):
    need(a.shape == shape and a.dtype in (np.float32, np.float64) and
         np.isfinite(a).all() and ((0 <= a) & (a <= 1)).all(), context)


def _directions(T, Z, vol, median, g, slopes):
    D = T * Z > 0
    low = vol <= median
    hd = np.where(low, g['trend_disagree_low'], g['trend_disagree_high'])
    # Phase 1D verified all agreement gains are exactly zero.
    raw = np.empty((len(T), 5), dtype=np.float64)
    raw[:, 0] = expit(g['trend_all'] * T)
    raw[:, 1] = np.where(D, expit(g['trend_disagree'] * T), 0.5)
    raw[:, 2] = np.where(D, expit(hd * T), 0.5)
    raw[:, 3] = expit(g['Q_displacement_continuation'] * Z)
    raw[:, 4] = np.where(D, raw[:, 3], 0.5)
    cal = np.empty_like(raw)
    for j, name in enumerate(ARMS[:4]):
        s = slopes[name]
        need(np.isfinite(s['slope']) and s['slope'] > 0 and s['intercept'] == 0,
             'direction slope or intercept ' + name)
        p = raw[:, j]
        cal[:, j] = np.where(p == 0.5, 0.5, expit(s['slope'] * logit(np.clip(p, 1e-12, 1-1e-12))))
    cal[:, 4] = np.where(D, cal[:, 3], 0.5)
    return D, low, raw, cal


def _verify_directions(d, median, gains, slopes):
    T, Z, vol = d['T'], d['Z'], d['vol']
    D, low, raw, cal = _directions(T, Z, vol, median, gains, slopes)
    errors = {}
    for key, values in [('D', D), ('low', low)]:
        need(d[key].dtype == np.bool_ and np.array_equal(d[key], values), key + ' membership')
    for key, reconstructed in [('raw', raw), ('calibrated', cal)]:
        p = d[key]
        _check_prob(p, raw.shape, key + ' direction')
        need(p.dtype == np.float64, 'direction precision')
        errors[key] = float(np.max(np.abs(p - reconstructed)))
        need(errors[key] <= 2e-13, key + ' direction algebra')
        for level in (0.45, 0.5, 0.55):
            need(np.array_equal(np.sign(p-level), np.sign(reconstructed-level)),
                 key + ' direction side or screen differs from reconstruction')
        need(np.all(p[~D, 1:3] == .5) and np.all(p[~D, 4] == .5) and
             np.array_equal(p[D, 4], p[D, 3]), key + ' neutrality or QD inheritance')
        need(np.all((p[D, 2]-.5)*(p[D, 3]-.5) >= 0), key + ' P2 versus Q sign')
    need(np.all((d['raw']-.5)*(d['calibrated']-.5) >= 0) and
         np.all(d['calibrated'][d['raw']==.5] == .5), 'calibration sign reversal or broken tie')
    # A positive logit slope can only collapse an original call to a tie within
    # machine rounding. This never changes the .45 or .55 entry thresholds.
    tied = (d['calibrated'] == .5) & (d['raw'] != .5)
    need(np.all(np.abs(d['raw'][tied]-.5) <= 5e-16), 'unexplained tie under calibration')
    errors['numerical_ties'] = int(tied.sum())
    return errors


def _verify_breakout(b, calibration, cutoff, old_b, expected_error):
    raw, cal = b['raw'], b['calibrated']
    for name in ('raw', 'calibrated'):
        _check_prob(b[name], (len(b['timestamp']),), name + ' breakout')
    need(raw.dtype == np.float32, 'Phase 1 breakout raw precision')
    s, c = calibration['slope'], calibration['intercept']
    need(np.isfinite([s, c]).all() and s > 0, 'breakout calibration')
    # Keep the original float32 sigmoid input and its promotion semantics.
    with np.errstate(divide='ignore'):
        rebuilt = expit(s * logit(np.clip(raw, 1e-12, 1-1e-12)) + c)
    error = float(np.max(np.abs(cal.astype(float)-rebuilt.astype(float))))
    tol = 2*np.finfo(cal.dtype).eps
    need(error <= tol, 'breakout calibration precision')
    screen = lambda p: p.astype(float) >= cutoff
    need(np.array_equal(screen(cal), screen(rebuilt)), 'calibrated breakout screen')
    old_b = old_b.reshape(-1)
    _check_prob(old_b, raw.shape, 'Phase 1 E predictions')
    prev_error = float(np.max(np.abs(raw-old_b)))
    need(prev_error <= 1e-7 and abs(prev_error - expected_error) < 1e-12 and
         np.array_equal(screen(raw), screen(old_b)), 'historical raw breakout comparison')
    return {'calibrated_max_abs': error, 'calibrated_tolerance': float(tol),
            'original_E_max_abs': prev_error}


def check_inputs(E: Path, A: Path, fold: int, seed: int):
    E, A = Path(E), Path(A)
    need(fold in (1, 2, 3) and seed in (42, 43, 44), 'fold/seed')
    cfg = json.loads((E/'CONFIG_FROZEN.json').read_bytes())
    need(tuple(cfg['arms']) == ARMS, 'original arm order')
    prep = json.loads((E/'data/preparation_checks.json').read_bytes())
    checks = [r for r in prep['checks'] if r['fold'] == fold and r['seed'] == seed]
    need(len(checks) == 1 and prep['status'] == 'pass', 'Phase 1E preparation record')
    expected = checks[0]
    start, end = [int(pd.Timestamp(s).timestamp()*1000)
                  for s in cfg['phase1_split_manifest']['folds'][fold-1]['E']]
    need((start, end) == tuple(int(pd.Timestamp(f'{y}-01-01', tz='UTC').timestamp()*1000)
                               for y in (2022+fold, 2023+fold)), 'evaluation boundaries')
    gains, median = _gains(A, cfg, fold)
    c = json.loads((E/f'data/fold{fold}_calibration.json').read_bytes())
    need(c['fold'] == fold and set(c['calibrators']) == set(ARMS[:4]), 'direction calibrators')
    stem = f'runs/phase1/fold{fold}_seed{seed}/'
    def historical(name):
        return _pinned(A/stem/name, cfg, 'gate_hierarchical_moe/' + stem + name)
    transform = json.loads(historical('transforms.json'))
    cutoff = float(transform['training_hit_prevalence'])
    need(cutoff == expected['B_min'] and 0 < cutoff < 1, 'frozen prevalence')
    with np.load(E/f'data/fold{fold}_direction.npz', allow_pickle=False) as archive:
        d = dict(archive)
    with np.load(E/f'data/fold{fold}_seed{seed}_breakout.npz', allow_pickle=False) as archive:
        b = dict(archive)
    need(set(d) == {'timestamp', 'T', 'Z', 'vol', 'D', 'low', 'raw', 'calibrated'}
         and set(b) == {'timestamp', 'raw', 'calibrated'}, 'unexpected prediction columns')
    T, Z, lv, eligible, _, _, fingerprints = _columns(A)
    lo, hi = (start-START)//STEP, (end-START)//STEP
    idx = np.flatnonzero(eligible[lo:hi]) + lo
    t = d['timestamp']
    need(t.dtype == np.int64 and b['timestamp'].dtype == np.int64 and
         len(idx) == expected['E_rows'] and np.array_equal(t, START + STEP*idx) and
         np.array_equal(t, b['timestamp']), 'full eligible decision clock')
    errors = {}
    for key, original in [('T', T), ('Z', Z), ('vol', lv)]:
        v = d[key]
        need(v.dtype == np.float64 and v.shape == t.shape and np.isfinite(v).all(), key)
        if key == 'vol':
            need((v >= 0).all(), 'negative volatility')
            v = np.log(np.maximum(v, 1e-8))
        err = float(np.max(np.abs(v-original[idx])))
        errors[key if key != 'vol' else 'log_vol'] = err
        need(err <= (1e-11 if key == 'vol' else 1e-13), key + ' versus stored feature')
    need(np.array_equal(np.sign(d['T']*d['Z']), np.sign(T[idx]*Z[idx])),
         'product sign versus stored feature')
    dg = _verify_directions(d, median, gains, c['calibrators'])
    with np.load(io.BytesIO(historical('predictions_e.npz')), allow_pickle=False) as prior:
        need(np.array_equal(prior['timestamp'], t), 'original Phase 1 E timestamps')
        bg = _verify_breakout(b, transform['breakout_calibration'], cutoff, prior['b'],
                              expected['baseline_E_max_abs'])
    return {'fold': fold, 'seed': seed, 'cutoff': cutoff, 'eligible': len(t),
            'start_ms': start, 'end_exclusive_ms': end, 'arms': list(ARMS),
            'median': median, 'gains': gains, 'direction_calibrators': c['calibrators'],
            'breakout_calibration': transform['breakout_calibration'],
            'csv_inputs': fingerprints, 'feature_max_abs': errors,
            'direction_reconciliation': dg, 'breakout_reconciliation': bg,
            'direction_dtypes': {k: str(v.dtype) for k, v in d.items()},
            'breakout_dtypes': {k: str(v.dtype) for k, v in b.items()}}
