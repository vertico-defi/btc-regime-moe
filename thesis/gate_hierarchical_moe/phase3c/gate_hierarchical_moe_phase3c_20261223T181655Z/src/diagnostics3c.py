"""Aggregate post-replay diagnostics for one frozen Phase 3C fold/seed.

The caller supplies aligned historical streams, replay masks and *purged*
labels after replay. No I/O for prices, model artifacts or live data. The
five masks for each gated policy progressively restrict to eligible origins,
annual permission, native breakout passes, those also flat and available,
and native fills. The replication_breakout mask follows the prior unguarded
breakout_pass convention solely for historical parity. A context row uses the whole eligible stratum, with scores
on observed, calendar-permitted labels. A blank numeric field means undefined.
"""
import csv
from itertools import combinations
import os
from pathlib import Path
import tempfile

import numpy as np

CORE = ("F", "A", "N", "S", "Aj", "Nj")
ARMS = CORE + ("Aj_eq", "Nj_eq")
BANK = {"F": "P", "A": "P", "N": "P", "Aj": "P_Aj", "Nj": "P_Nj",
        "Aj_eq": "P_Aj", "Nj_eq": "P_Nj"}
GATES = ("A", "N", "Aj", "Nj")
FIXED = {"p10": .10, "p15": .15, "p20": .20, "p30": .30, "p40": .40, "p50": .50}
EDGES = np.array([0., .1, .2, .3, .4, .5, .6, .7, .8, 1.])
PAIRS = (("N", "A"), ("N", "F"), ("A", "F"), ("N", "S"),
         ("Nj", "Aj"), ("Nj", "Nj_eq"), ("Aj", "Aj_eq"))
ATOL = 1e-12
END_MS = 1767225600000


def _check(condition, what):
    if not condition:
        raise ValueError(what)


def _array(x, shape, kind, name):
    v = np.asarray(x)
    _check(v.shape == shape and v.dtype.kind in kind, name + " dimensions or dtype")
    return v


def _p(x, shape, name):
    v = _array(x, shape, 'fiu', name).astype(np.float64, copy=False)
    _check(np.isfinite(v).all() and (v >= 0).all() and (v <= 1).all(), name + " probability")
    return v


def _count(v):
    return int(np.count_nonzero(v))


def _mean(x):
    return float(np.mean(x)) if x.size else None


def _ratio(x, n):
    return float(x / n) if n else None


def _corr(x, y):
    if x.size < 2 or not np.ptp(x) or not np.ptp(y):
        return None
    return float(np.corrcoef(x, y)[0, 1])


def _nll(y, p):
    # Reporting only. Never clip a policy input.
    return -np.log(np.clip(np.where(y, p, 1 - p), 1e-12, 1.))


def _quantiles(x):
    q = np.quantile(x, [.05, .25, .50, .75, .95]) if x.size else (None,) * 5
    return dict(zip(('q05', 'q25', 'median', 'q75', 'q95'), q))


def _call(p):
    return (p >= .55).astype(np.int8) - (p <= .45).astype(np.int8)


def _class_metrics(y, pred, name):
    tp, fp = _count(y & pred), _count(~y & pred)
    fn, tn = _count(y & ~pred), _count(~y & ~pred)
    return {name + key: value for key, value in dict(
        tp=tp, fp=fp, fn=fn, tn=tn, precision=_ratio(tp, tp + fp),
        recall=_ratio(tp, tp + fn), f1=_ratio(2 * tp, 2 * tp + fp + fn)).items()}


def _direction(y, p, full=False):
    """y is True for upper. Coverage denominator is all observed hits.

    Ties are omitted from ordinary accuracy. Selective class metrics condition
    on a nonzero 0.45/0.55 call. Coverage is always reported separately.
    """
    distinct, select = p != .5, _call(p) != 0
    ok = (p > .5) == y
    row = dict(hits=y.size, upper=_count(y), lower=_count(~y), ties=_count(~distinct),
               non_tie=_count(distinct), correct=_count(ok & distinct),
               accuracy=_mean(ok[distinct]), selective_calls=_count(select),
               selective_correct=_count(ok & select), selective_accuracy=_mean(ok[select]),
               selective_coverage=_mean(select), direction_log_loss=_mean(_nll(y, p)),
               direction_brier=_mean((p - y)**2))
    if full:
        for use, prefix in ((distinct, ''), (select, 'selective_')):
            row.update(_class_metrics(y[use], p[use] > .5, prefix + 'upper_'))
            row.update(_class_metrics(~y[use], p[use] < .5, prefix + 'lower_'))
    return row


class _Tables:
    """Stream tables into one private staging directory. Publish after checks."""
    def __init__(self, path):
        self.path, self.files, self.writers = path, {}, {}

    def add(self, table, **row):
        if table not in self.writers:
            f = (self.path / (table + '.csv')).open('x', newline='', encoding='utf8')
            self.files[table] = f
            self.writers[table] = csv.DictWriter(f, fieldnames=list(row))
            self.writers[table].writeheader()
        writer = self.writers[table]
        _check(row.keys() == set(writer.fieldnames), "inconsistent fields in " + table)
        writer.writerow(row)

    def close(self):
        for f in self.files.values():
            try:
                f.flush()
                os.fsync(f.fileno())
            finally:
                f.close()


def _verify_forecasts(t, B, h, banks, weights, ps, native, calendar, labels):
    t = np.asarray(t)
    n = t.size
    _check(t.ndim == 1 and n and t.dtype.kind in "iu" and (t[1:] > t[:-1]).all()
           and (t % 60000 == 0).all() and t[0] >= 0 and t[-1] < END_MS, "historical UTC clock")
    _check(np.isfinite(native) and 0 < native < 1, "invalid native cutoff")
    B = _p(B, (n,), "breakout")
    h = _array(h, (n, 5), 'fiu', 'context')
    _check(np.isfinite(h).all(), "nonfinite context")
    calendar = _array(calendar, (n,), "b", "calendar")
    labels = _array(labels, (n,), "iu", "labels")
    _check(np.isin(labels, (-1, 0, 1, 2)).all(), "invalid outcome code")
    labels = np.where(calendar, labels.astype(np.int8), -1)
    _check(set(banks) == set(BANK.values()) and set(weights) == set(GATES)
           and set(ps) == set(ARMS), "wrong bank, arm or gate registry")
    banks = {k: _p(v, (n, 4), k) for k, v in banks.items()}
    weights = {k: _p(v, (n, 4), k) for k, v in weights.items()}
    ps = {k: _p(v, (n,), k) for k, v in ps.items()}
    for arm, bank in BANK.items():
        q = banks[bank]
        if arm in GATES:
            w = weights[arm]
            _check(np.max(abs(w.sum(axis=1) - 1)) <= ATOL, f"{arm} weights not normalized")
            expected = (q * w).sum(axis=1)
        else:
            expected = q.mean(axis=1)
        _check(np.max(abs(ps[arm] - expected)) <= ATOL, f"{arm} direction does not match bank")
        _check(np.array_equal(_call(ps[arm]), _call(expected)), f"{arm} changed call on reconstruction")
    for p in ps.values():
        _check(np.max(abs(B * p + B * (1 - p) + (1 - B) - 1)) <= ATOL, "joint simplex")
    a, n0 = banks['P_Aj'].mean(axis=1), banks['P_Nj'].mean(axis=1)
    decomposition = (ps['Nj'] - n0) + (n0 - a) - (ps['Aj'] - a)
    _check(np.max(abs(ps["Nj"] - ps["Aj"] - decomposition)) <= ATOL, "joint decomposition")
    return B, h, banks, weights, ps, calendar, labels


def _contexts(h, strata):
    n = len(h)
    for j in (3, 4):
        _check(np.isin(h[:, j], (0, 1)).all(), "nonbinary I or D")
    aliases = {'vol_tertile': 'volatility_tertile', **{
        f'h{i}_tertile': f'h{i}_A_fit_tertile' for i in range(3)}}
    levels = {aliases.get(k, k): values for k, values in strata.items()}
    _check(len(levels) == len(strata), 'ambiguous stratum names')
    for j, k in ((3, 'I'), (4, 'D')):
        if k in levels:
            _check(np.array_equal(levels[k], h[:, j]), k + " disagrees with h")
        levels[k] = h[:, j].astype(int)
    for dim, values in sorted(levels.items()):
        v = _array(values, (n,), 'iufbUS', dim)
        _check(v.dtype.kind in 'US' or np.isfinite(v).all(), "nonfinite stratum")
        observed = np.unique(v)
        if dim in ('I', 'D'):
            observed = (0, 1)
        elif 'tertile' in dim and v.dtype.kind not in 'US':
            _check(np.isin(v, (0, 1, 2)).all(), "tertile codes must be 0,1,2")
            observed = (0, 1, 2)
        _check(len(observed) <= 64, "expected categorical A-fit strata")
        for level in observed:
            yield dim, level, v == level


def _expert_rows(tables, q, y, h, meta):
    """q/h already subset to the requested population, y=-1 means unknown."""
    use = y > 0
    target, hit_q = y[use] == 1, q[use]
    uniform = hit_q.mean(axis=1)
    loss = _nll(target, uniform)
    brier = (uniform - target)**2
    for i in range(4):
        p = hit_q[:, i]
        tables.add('experts', **meta, expert=f'E{i+1}', n=len(q),
                   observed=_count(y >= 0), **_direction(target, p),
                   uniform_log_loss=_mean(loss), uniform_brier=_mean(brier),
                   log_loss_gain=_mean(loss - _nll(target, p)),
                   brier_gain=_mean(brier - (p - target)**2),
                   **{f'mean_h{j}': _mean(h[:, j]) for j in range(5)})
    spread = _mean(np.ptp(q, axis=1))
    std = _mean(np.std(q, axis=1))
    both = _count((q.min(axis=1) < .5) & (q.max(axis=1) > .5))
    for i, j in combinations(range(4), 2):
        a, b = q[:, i], q[:, j]
        lab = (a != .5) & (b != .5)
        ua, ub = _call(a), _call(b)
        mask = lab[use]
        err_a = ((hit_q[:, i] > .5) != target) & mask
        err_b = ((hit_q[:, j] > .5) != target) & mask
        tables.add('pairs', **meta, left=f'E{i+1}', right=f'E{j+1}', n=len(q),
                   correlation=_corr(a, b), mean_abs_diff=_mean(abs(a - b)),
                   mean_range=spread, mean_between_std=std, both_sides=both,
                   non_tie=_count(lab), side_disagreement=_count(lab & ((a > .5) != (b > .5))),
                   left_ties=_count(a == .5), right_ties=_count(b == .5),
                   equal=_count(a == b), duplicate=int(np.array_equal(a,b)) if len(a) else None,
                   left_constant=int(np.ptp(a) == 0) if len(a) else None,
                   right_constant=int(np.ptp(b) == 0) if len(b) else None,
                   call_disagreement=_count(ua != ub), opposite=_count(ua * ub == -1),
                   trade_vs_skip=_count((ua == 0) != (ub == 0)),
                   hits=len(target), non_tie_hits=_count(mask),
                   both_wrong=_count(err_a & err_b), only_left_wrong=_count(err_a & ~err_b),
                   only_right_wrong=_count(err_b & ~err_a),
                   both_correct=_count(mask & ~err_a & ~err_b),
                   error_correlation=_corr(target - hit_q[:, i], target - hit_q[:, j]))


def _routing(tables, arm, q, w, p, y, meta):
    n = len(q)
    avg, mn, mx = q.mean(axis=1), q.min(axis=1), q.max(axis=1)
    spread = mx - mn
    feasible = _call(mn) != _call(mx)
    opposite = (mn <= .45) & (mx >= .55)
    change = _call(p) != _call(avg)
    _check(not (change & ~feasible).any(), f"{arm} call outside feasible set")
    tv = .5 * abs(w - .25).sum(axis=1)
    movement = abs(p - avg)
    _check((movement <= spread * tv + ATOL).all(), f"{arm} movement bound")
    high = w.max(axis=1)
    chosen = w == high[:, None]
    credit = chosen / chosen.sum(axis=1)[:, None]
    entropy = -(w * np.log(w, where=w > 0, out=np.zeros_like(w))).sum(axis=1)
    hit = y > 0
    pred, target = q[hit], y[hit] == 1
    losses = _nll(target[:, None], pred)
    uniform_loss = _nll(target, avg[hit])
    tables.add('routing', **meta, arm=arm, n=n, feasible=_count(feasible),
               opposite_possible=_count(opposite), actual_change=_count(change),
               used_fraction=_ratio(_count(change), _count(feasible)), mean_range=_mean(spread),
               mean_tv=_mean(tv), mean_max_weight=_mean(high), mean_entropy=_mean(entropy),
               effective_experts=_mean(np.exp(entropy)), mean_movement=_mean(movement),
               max_movement=float(movement.max()) if n else None, mean_bound=_mean(spread * tv),
               max_weight_over_090=_mean(high > .90),
               sign_changes=_count((p - .5) * (avg - .5) < 0),
               opposite_calls=_count(_call(p) * _call(avg) == -1),
               hit_support=len(target), top_weight_loss=_mean((losses * credit[hit]).sum(axis=1)),
               top_weight_beats_uniform_fraction=_mean(((losses < uniform_loss[:, None])
                                                        * credit[hit]).sum(axis=1)),
               top_weight_ties=_count(chosen[hit].sum(axis=1) > 1),
               gate_log_loss_gain=_mean(uniform_loss - _nll(target, p[hit])))
    for i in range(4):
        z = w[:, i]
        tables.add('weights', **meta, arm=arm, expert=f'E{i+1}', n=n,
                   mean_weight=_mean(z), std_weight=float(np.std(z)) if n else None,
                   **_quantiles(z), mean_abs_step=_mean(abs(np.diff(z))),
                   fractional_max_utilisation=_mean(credit[:, i]), fraction_over_090=_mean(z > .9))


def _bank_tables(tables, h, banks, weights, ps, y, strata, populations, availability, filled):
    q0 = banks['P']
    g0 = (q0 > .5).sum(axis=1)
    ties0 = (q0 == .5).sum(axis=1)
    common_code = (5 * g0 + ties0) * 25
    for name in ('P', 'P_Aj', 'P_Nj'):
        q = banks[name]
        vote_code = common_code + 5 * (q > .5).sum(axis=1) + (q == .5).sum(axis=1)
        arms = [arm for arm in BANK if BANK[arm] == name]

        def subsets():
            for pop, m in populations.items():
                yield pop, '', '', '', m
            for arm in arms:
                key = arm + '@native'
                yield 'available', arm, '', '', populations['breakout'] & availability[key]
                yield 'fills', arm, '', '', filled[key]
            for dim, level, mask in _contexts(h, strata):
                yield 'context', '', dim, level, mask

        for pop, owner, dim, level, mask in subsets():
            meta = dict(bank=name, population=pop, stratum=dim, level=level)
            subset, labels = q[mask], y[mask]
            _expert_rows(tables, subset, labels, h[mask], dict(meta, arm=owner))
            if pop != 'context':
                counts = np.bincount(vote_code[mask], minlength=625)
                for code in np.flatnonzero(counts):
                    original, local = divmod(int(code), 25)
                    tables.add('votes', **meta, arm=owner, g0=original // 5, ties0=original % 5,
                               votes=local // 5, ties=local % 5, n=int(counts[code]))
            for arm in arms:
                if arm in GATES and owner in ('', arm):
                    _routing(tables, arm, subset, weights[arm][mask], ps[arm][mask], labels, meta)


def _comparisons(tables, ps, banks, populations, availability, filled):
    for left, right in PAIRS:
        a, b = ps[left], ps[right]
        ka, kb = left + "@native", right + "@native"
        common = populations["breakout"]
        both = common & availability[ka] & availability[kb]
        ca, cb = _call(a), _call(b)
        for pop, mask in (('eligible', populations['eligible']), ('calendar', populations['calendar']),
                          ('breakout', common), ('both_available', both),
                          ('replication_breakout', populations['replication_breakout'])):
            u, v = ca[mask], cb[mask]
            ea, eb = filled[ka][mask], filled[kb][mask]
            same = ea & eb & (u == v)
            union = _count(ea) + _count(eb) - _count(same)
            prior = (ea ^ eb) & ~both[mask]
            hist = np.bincount(3 * (u + 1) + v + 1, minlength=9)
            _check(hist.sum() == len(u), "call table identity")
            base = ('short', 'skip', 'long')
            tables.add('call_tables', left=left, right=right, population=pop, n=len(u),
                       changes=_count(u != v), change_fraction=_mean(u != v),
                       sign_changes=_count((a[mask] - .5) * (b[mask] - .5) < 0),
                       opposing_calls=_count(u * v == -1), mean_abs_shift=_mean(abs(a[mask] - b[mask])),
                       matched=_count(same), union=union, jaccard=_ratio(_count(same), union),
                       opposite_fills=_count(ea & eb & (u != v)),
                       left_only_no_fill_other=_count(ea & ~eb), right_only_no_fill_other=_count(eb & ~ea),
                       one_sided_with_prior_state_gap=_count(prior),
                       prior_state_fraction=_ratio(_count(prior), _count(ea ^ eb)),
                       **{base[i // 3] + '_' + base[i % 3]: int(f) for i, f in enumerate(hist)})
    aj, nj = banks['P_Aj'].mean(axis=1), banks['P_Nj'].mean(axis=1)
    for pop, mask in populations.items():
        for term, delta in [('Nj_gate', ps['Nj'] - nj), ('bank', nj - aj),
                            ('minus_Aj_gate', aj - ps['Aj']), ('total', ps['Nj'] - ps['Aj'])]:
            d = delta[mask]
            tables.add('decomposition', population=pop, term=term, n=len(d),
                       mean=_mean(d), mean_abs=_mean(abs(d)), **_quantiles(d))


def _breakout(tables, b, y, calendar, thresholds, native):
    observed = y >= 0
    p, positive = b[observed], y[observed] > 0
    info = dict(eligible=len(b), calendar=_count(calendar), observed=len(p),
                censored=_count(calendar & ~observed), coverage=_ratio(len(p), _count(calendar)),
                hits=_count(positive), mean_b=_mean(p), hit_rate=_mean(positive),
                log_loss=_mean(_nll(positive, p)), brier=_mean((p - positive)**2), **_quantiles(p))
    previous = len(p)
    for key, threshold in sorted(thresholds.items(), key=lambda item: item[1]):
        predicted = p >= threshold
        _check(_count(predicted) <= previous, "nonmonotone breakout pass count")
        previous = _count(predicted)
        tables.add('breakout', threshold_id=key, cutoff=threshold, delta_native=threshold - native,
                   **info, passes=previous, **_class_metrics(positive, predicted, ""))
    for pop, values in [('eligible', b), ('calendar', b[calendar]), ('observed', p)]:
        tables.add('breakout_distribution', population=pop, n=len(values), mean=_mean(values),
                   std=float(np.std(values)) if values.size else None, **_quantiles(values))
    _reliability(tables, 'breakout', '', p, positive)


def _reliability(tables, kind, arm, p, positive):
    # Deciles to replicate the prior scoring tables. bins.csv uses the new edges.
    group = np.minimum((p * 10).astype(np.int64), 9)
    for j in range(10):
        use = group == j
        tables.add('reliability', kind=kind, arm=arm, bin=j, n=_count(use),
                   positives=_count(positive & use), mean_probability=_mean(p[use]),
                   observed_fraction=_mean(positive[use]))


def _scores(tables, arm, b, p, y, scope, threshold):
    use = scope & (y >= 0)
    score, direction, outcome = b[use], p[use], y[use]
    hit, up, down = outcome > 0, outcome == 1, outcome == 2
    pu, pd = score * direction, score * (1 - direction)
    true = np.where(up, pu, np.where(down, pd, 1 - score))
    brier = (pu - up)**2 + (pd - down)**2 + ((1 - score) - ~hit)**2
    tables.add('scores', arm=arm, population=threshold, n=_count(scope), observed=len(outcome),
               censored=_count(scope & ~use), neither=_count(~hit),
               joint_log_loss=_mean(-np.log(np.clip(true, 1e-12, 1))), joint_brier=_mean(brier),
               **_direction(up[hit], direction[hit], full=True))
    if threshold == 'calendar':
        _reliability(tables, "direction", arm, direction[hit], up[hit])


def _bins(tables, arm, b, p, y, calendar, screen, fills, returns, timeout):
    direction = _call(p) != 0
    group = np.searchsorted(EDGES[1:-1], b, side='right')
    for pop, mask in (('eligible', calendar), ('directional', calendar & direction),
                      ('native_screen', screen & direction), ('fills', fills)):
        processed = 0
        for i, (lo, hi) in enumerate(zip(EDGES, EDGES[1:])):
            m = mask & (group == i)
            observed = m & (y >= 0)
            hit = m & (y > 0)
            non_tie = hit & (p != .5)
            correct = ((p[non_tie] > .5) == (y[non_tie] == 1))
            real = m & fills
            r = returns[real]
            tables.add('bins', arm=arm, population=pop, lo=lo, hi=hi, n=_count(m),
                       observed=_count(observed), censored=_count(m & ~observed), hits=_count(hit),
                       mean_b=_mean(b[observed]), hit_rate=_ratio(_count(hit), _count(observed)),
                       upper=_count(m & (y == 1)), lower=_count(m & (y == 2)), non_tie=_count(non_tie),
                       correct=_count(correct), direction_accuracy=_mean(correct), filled=len(r),
                       timeout_n=_count(timeout & real), timeout_share=_mean(timeout[real]),
                       mean_return_bps=_mean(1e4 * r), log_growth=float(np.log1p(r).sum()) if len(r) else None)
            processed += _count(m)
        _check(processed == _count(mask), "unassigned probability bin")


def _policies(tables, ps, B, y, calendar, thresholds, native, availability, filled, trade_returns, timeouts):
    registry = {f'{a}@{code}' for a in ARMS for code in thresholds if a in CORE or code == 'native'}
    for mapping in (availability, filled, trade_returns, timeouts):
        _check(set(mapping) == registry, "incorrect replay key set")
    for arm in ARMS:
        p = ps[arm]
        side = _call(p)
        _scores(tables, arm, B, p, y, calendar, 'calendar')
        for code, cutoff in thresholds.items():
            if code != 'native' and arm not in CORE:
                continue
            key = f'{arm}@{code}'
            flat, fills, timeout = (_array(v[key], B.shape, 'b', key)
                                    for v in (availability, filled, timeouts))
            ret = _array(trade_returns[key], B.shape, 'f', key)
            screen = calendar & (B >= cutoff)
            direction = screen & (side != 0)
            orders = direction & flat
            _check(not (fills & ~orders).any(), key + " fills outside entry rule")
            _check(not (timeout & ~fills).any(), key + " timeout without fill")
            _check(np.isnan(ret[~fills]).all() and np.isfinite(ret[fills]).all()
                   and (ret[fills] > -1).all(), key + " missing return, insolvency or non-fill return")
            known = fills & (y >= 0)
            favorable = (fills & (y > 0)) & ((side > 0) == (y == 1))
            hits = _count(fills & (y > 0))
            tables.add('funnel', policy=key, cutoff=cutoff, delta_native=cutoff - native,
                       eligible=len(B), calendar=_count(calendar), breakout=_count(screen),
                       directional=_count(direction), available=_count(orders), orders=_count(orders),
                       fills=_count(fills), cancellations=_count(orders & ~fills),
                       blocked=_count(direction & ~flat), long=_count(fills & (side == 1)),
                       short=_count(fills & (side == -1)), observed=_count(known),
                       mean_b=_mean(B[known]), hit_rate=_ratio(hits, _count(known)),
                       favorable=_count(favorable), adverse=hits - _count(favorable),
                       neither=_count(fills & (y == 0)), censored=_count(fills & (y < 0)),
                       timeouts=_count(timeout), timeout_share=_ratio(_count(timeout), _count(fills)),
                       log_growth=float(np.log1p(ret[fills]).sum()))
            _scores(tables, arm, B, p, y, screen, code)
            if code == 'native':
                _bins(tables, arm, B, p, y, calendar, screen, fills, ret, timeout)


def analyze(outdir: Path, t, B, h, banks, weights, ps, native, calendar, labels, strata,
            availability, filled, trade_returns, timeouts):
    """Write per-cell aggregate CSVs after independently validated replay.

    Native and fixed paths have keys arm@native and arm@pXX. Each policy
    array is indexed by the originating minute, including fills and exits.
    Non-fills have NaN return and no timeout flag. availability marks the
    pre-decision flat, no-pending state. Input strata use externally fixed
    A-fit edges (integer tertiles 0/1/2), never edges learned on these rows.
    Input labels are -1 for unknown, 0 neither, 1 up, 2 down. The code
    additionally masks all rows failing the caller's annual calendar guard.
    """
    B, h, banks, weights, ps, calendar, labels = _verify_forecasts(
        t, B, h, banks, weights, ps, native, calendar, labels)
    thresholds = {'native': float(native), **FIXED}
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=outdir) as stage:
        tables = _Tables(Path(stage))
        try:
            _breakout(tables, B, labels, calendar, thresholds, native)
            _policies(tables, ps, B, labels, calendar, thresholds, native,
                      availability, filled, trade_returns, timeouts)
            pops = dict(eligible=np.ones(len(B), bool), calendar=calendar,
                        breakout=calendar & (B >= native),
                        replication_breakout=B >= native)
            _bank_tables(tables, h, banks, weights, ps, labels, strata, pops, availability, filled)
            _comparisons(tables, ps, banks, pops, availability, filled)
        finally:
            tables.close()
        for source in sorted(Path(stage).glob('*.csv')):
            os.replace(source, outdir / source.name)
    return sorted(tables.files)


def _read(path, table):
    with (Path(path) / (table + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def _equal(left, right, key):
    # For post-replay *summaries* only. No decisions use a tolerance.
    if left in (None, '') or right in (None, ''):
        _check(left in (None, '') and right in (None, ''), 'undefined field mismatch ' + str(key))
    else:
        _check(abs(float(left) - float(right)) <= 1e-12, f"{key}: {left} vs {right}")


def _prior_targets(path):
    """Project Phase 3C diagnostics onto the historical aggregate schemas."""
    targets = {}

    def add(phase, table, keys, **values):
        entry = targets.setdefault((phase, table), {}).setdefault(keys, {})
        for k, value in values.items():
            if k in entry:
                _equal(entry[k], value, (phase, table, keys, k))
            entry[k] = value

    def plain(row, names):
        return {name: row[name] for name in names.split()}

    def label(phase, mask):
        return {'eligible': ('all' if phase == 'a' else 'eligible'),
                'calendar': 'calendar_permitted', 'replication_breakout': 'breakout_pass'}[mask]

    base = ('eligible', 'calendar', 'replication_breakout')
    for row in _read(path, 'pairs'):
        mask, bank = row['population'], row['bank']
        if mask not in base:
            continue
        for phase in ('a', 'b') if bank == 'P' else ('b',):
            name = 'P0' if bank == 'P' else bank
            keys = (name, label(phase, mask), row['left'], row['right'])
            add(phase, 'diversity', keys, origins=row['n'], mean_abs_difference=row['mean_abs_diff'],
                opposing_threshold=row['opposite'], mean_row_range=row['mean_range'],
                **plain(row, 'correlation non_tie side_disagreement left_ties right_ties mean_between_std both_sides'))
    for table in ('weights', 'routing'):
        for row in _read(path, table):
            arm, mask = row['arm'], row['population']
            phase = 'a' if arm in ('A', 'N') else 'b'
            if mask in base:
                experts = [row['expert']] if table == 'weights' else ['E1', 'E2', 'E3', 'E4']
                for expert in experts:
                    keys = (arm, label(phase, mask), expert)
                    fields = plain(row, 'mean_weight q05 q25 median q75 q95 std_weight fraction_over_090 fractional_max_utilisation') if table == 'weights' else dict(
                        mean_effective_experts=row['effective_experts'], mean_max_weight=row['mean_max_weight'],
                        mean_row_entropy=row['mean_entropy'])
                    add(phase, 'routing', keys, origins=row['n'], **fields)
            elif mask == 'context':
                keys = ('' if phase == 'a' else arm, row['stratum'], row['level'])
                prefix = arm + '_' if phase == 'a' else ''
                if table == 'weights':
                    fields = {prefix + 'mean_weight_' + row['expert']: row['mean_weight']}
                else:
                    fields = {prefix + k: row[k] for k in ('top_weight_loss','top_weight_beats_uniform_fraction','top_weight_ties')}
                add(phase, 'context', keys, origins=row['n'], **fields)
    for row in _read(path, 'experts'):
        if row['population'] != 'context':
            continue
        bank = row['bank']
        keys = ('' if bank == 'P' else bank[2:], row['stratum'], row['level'])
        add('a' if bank == 'P' else 'b', 'context', keys,
            **{row['expert'] + '_log_loss': row['direction_log_loss']}, hit_support=row['hits'],
            **plain(row, 'uniform_log_loss mean_h0 mean_h1 mean_h2 mean_h3 mean_h4'))
    for row in _read(path, 'scores'):
        arm, mask = row['arm'], row['population']
        if arm not in CORE or mask not in ('calendar', 'native'):
            continue
        keys = (arm, 'all' if mask == 'calendar' else 'B_pass')
        add('a' if arm in ('F','A','N','S') else 'b', 'forecast_scores', keys,
            eligible=row['n'], **plain(row, 'observed censored hits upper lower ties non_tie accuracy selective_calls selective_accuracy direction_log_loss direction_brier joint_log_loss joint_brier'))
    return targets


def compare_prior(outdir, fold, seed, review_a, review_b):
    """Compare with authenticated 3A/B review directories for the same E cell."""
    targets = _prior_targets(outdir)
    shapes = {'a': {'diversity': 18, 'routing': 24, 'context': 16, 'forecast_scores': 8},
              'b': {'diversity': 54, 'routing': 24, 'context': 32, 'forecast_scores': 4}}
    counts = {}
    for phase, directory in [('a', review_a), ('b', review_b)]:
        for table, n in shapes[phase].items():
            expected = targets[phase, table]
            _check(len(expected) == n, f"wrong target set for {phase}/{table}")
            matched = set()
            for row in _read(directory, table):
                if int(row['fold']) != fold or int(row['seed']) != seed:
                    continue
                _check(int(row['year']) == 2022 + fold, 'reference year mismatch')
                if table == 'diversity':
                    key = (row.get('bank', 'P0'), row['subset'], row['expert_left'], row['expert_right'])
                elif table == 'routing':
                    key = (row['arm'], row['subset'], row['expert'])
                elif table == 'context':
                    if row['period'] != 'E':
                        continue
                    key = (row.get('arm', ''), row['context'], str(int(float(row['level']))))
                else:
                    if row['mode'] != 'raw':
                        continue
                    key = (row['arm'], row['subset'])
                if key in expected:
                    _check(key not in matched, f"duplicate reference {phase}/{table}/{key}")
                    for field, value in expected[key].items():
                        _equal(row[field], value, (phase, table, key, field))
                    matched.add(key)
            _check(matched == expected.keys(), f"missing {phase}/{table} reference rows")
            counts[phase + '_' + table] = len(matched)
    return dict(status='pass', fold=int(fold), seed=int(seed), checked_rows=counts,
                mask_note='replication_breakout includes all b passes, separate from calendar-permitted breakout')


def verify_tables(outdir):
    """Check compact count/ratio evidence independently, without price paths."""
    counts = {}

    def table(name, keys, expected=None):
        rows = _read(outdir, name)
        counts[name] = len(rows)
        indexed = {tuple(r[k] for k in keys.split()): r for r in rows}
        _check(bool(rows) and len(rows) == len(indexed), f"empty or duplicate {name}")
        if expected is not None:
            _check(set(indexed) == set(expected), "key set mismatch " + name)
        return indexed

    def total(row, cols):
        return sum(int(row[k]) for k in cols.split())

    def ratio(row, field, num, den):
        _equal(row[field], _ratio(num, den), field)

    def partition(r, field, components):
        _check(int(r[field]) == total(r, components), f"count mismatch {field} vs {components}")

    policies = {(f'{a}@{code}',) for a in ARMS for code in ('native', *FIXED) if a in CORE or code == 'native'}
    funnel = table('funnel', 'policy', policies)
    native = float(funnel['F@native',]['cutoff'])
    grid = dict(native=native, **FIXED)
    thresholds = table('breakout', 'threshold_id', [(code,) for code in grid])
    old = None
    for code, cutoff in sorted(grid.items(), key=lambda item: item[1]):
        r = thresholds[code,]
        _equal(r['cutoff'], cutoff, 'cutoff')
        partition(r, 'calendar', 'observed censored')
        partition(r, 'observed', 'tp fp tn fn')
        partition(r, 'passes', 'tp fp')
        partition(r, 'hits', 'tp fn')
        ratio(r, 'hit_rate', int(r['hits']), int(r['observed']))
        ratio(r, 'precision', int(r['tp']), int(r['passes']))
        ratio(r, 'recall', int(r['tp']), int(r['hits']))
        ratio(r, 'f1', 2 * int(r['tp']), total(r, 'hits passes'))
        _check(old is None or old >= int(r['passes']), "nonmonotone breakout counts")
        old = int(r['passes'])
    for (policy,), r in funnel.items():
        code = policy.split('@')[1]
        _equal(r['cutoff'], grid[code], 'policy threshold')
        _equal(r['delta_native'], grid[code] - native, 'policy delta')
        _equal(r['calendar'], thresholds[code,]['calendar'], 'calendar')
        _check(int(r['eligible']) >= int(r['calendar']) >= int(r['breakout'])
               >= int(r['directional']) >= int(r['available']) == int(r['orders'])
               >= int(r['fills']) >= int(r['timeouts']) >= 0, "funnel")
        partition(r, 'directional', 'orders blocked')
        partition(r, 'orders', 'fills cancellations')
        partition(r, 'fills', 'observed censored')
        partition(r, 'fills', 'long short')
        partition(r, 'observed', 'favorable adverse neither')
        ratio(r, 'hit_rate', total(r, 'favorable adverse'), int(r['observed']))
        ratio(r, 'timeout_share', int(r['timeouts']), int(r['fills']))
        _equal(r['breakout'], funnel['F@' + code,]['breakout'], 'common breakout')
    dist = table('breakout_distribution', 'population', [(k,) for k in ('eligible', 'calendar', 'observed')])
    for (subset,), r in dist.items():
        _equal(r['n'], thresholds['native',][subset], 'distribution support')
    scores = table('scores', 'arm population', [(a, c) for a in ARMS
                   for c in ('calendar', *grid) if a in CORE or c in ('calendar', 'native')])
    for (a, c), r in scores.items():
        partition(r, 'n', 'observed censored')
        partition(r, 'observed', 'hits neither')
        partition(r, 'hits', 'upper lower')
        partition(r, 'hits', 'non_tie ties')
        ratio(r, 'accuracy', int(r['correct']), int(r['non_tie']))
        ratio(r, 'selective_accuracy', int(r['selective_correct']), int(r['selective_calls']))
        ratio(r, 'selective_coverage', int(r['selective_calls']), int(r['hits']))
        _equal(r['observed'], thresholds['native' if c == 'calendar' else c,]['observed' if c == 'calendar' else 'passes'], 'score support')
    rel = table('reliability', 'kind arm bin', [('direction' if a else 'breakout', a, str(i))
                for a in ('', *ARMS) for i in range(10)])
    for a in ('', *ARMS):
        n = 0
        for i in range(10):
            r = rel['direction' if a else 'breakout', a, str(i)]
            ratio(r, 'observed_fraction', int(r['positives']), int(r['n']))
            n += int(r['n'])
        _equal(n, thresholds['native',]['hits' if a else 'observed'], 'reliability population')
    bins = table('bins', 'arm population lo', [(a, pop, str(lo)) for a in ARMS for pop in
                 ('eligible', 'directional', 'native_screen', 'fills') for lo in EDGES[:-1]])
    for r in bins.values():
        partition(r, 'n', 'observed censored')
        partition(r, 'hits', 'upper lower')
        ratio(r, 'hit_rate', int(r['hits']), int(r['observed']))
        ratio(r, 'direction_accuracy', int(r['correct']), int(r['non_tie']))
        ratio(r, 'timeout_share', int(r['timeout_n']), int(r['filled']))
    for arm in ARMS:
        f = funnel[arm + '@native',]
        for pop in ('eligible', 'directional', 'native_screen', 'fills'):
            rows = [bins[arm, pop, str(lo)] for lo in EDGES[:-1]]
            for key, col in [('filled', 'fills'), ('timeout_n', 'timeouts')]:
                _equal(sum(int(r[key]) for r in rows), f[col], 'bin ' + key)
            _equal(sum(float(r['log_growth'] or 0.) for r in rows), f['log_growth'], 'bin log growth')
            if pop != 'directional':
                _equal(sum(int(r['n']) for r in rows), f[{'eligible':'calendar','fills':'fills',
                                                           'native_screen':'directional'}[pop]], 'bin n')
    pairs = table('pairs', 'bank population stratum level arm left right')
    experts = table('experts', 'bank population stratum level arm expert')
    groups = {k[:5] for k in pairs}
    _check(set(pairs) == {(*k, 'E'+str(i), 'E'+str(j)) for k in groups
                          for i,j in combinations(range(1,5), 2)}, 'missing expert pairs')
    _check(set(experts) == {(*k, 'E'+str(i)) for k in groups for i in range(1,5)}, 'expert keys')
    for key, r in pairs.items():
        partition(r, 'call_disagreement', 'opposite trade_vs_skip')
        partition(r, 'non_tie_hits', 'only_left_wrong only_right_wrong both_wrong both_correct')
        _equal(r['n'], experts[key[:6]]['n'], 'paired support')
    for r in experts.values():
        partition(r, 'hits', 'upper lower')
        partition(r, 'hits', 'non_tie ties')
        ratio(r, 'accuracy', int(r['correct']), int(r['non_tie']))
        ratio(r, 'selective_coverage', int(r['selective_calls']), int(r['hits']))
        if int(r['hits']):
            _equal(r['log_loss_gain'], float(r['uniform_log_loss']) - float(r['direction_log_loss']), 'loss gain')
            _equal(r['brier_gain'], float(r['uniform_brier']) - float(r['direction_brier']), 'brier gain')
    votes = table('votes', 'bank population stratum level arm g0 ties0 votes ties')
    for k in groups:
        if k[1] != 'context':
            _equal(sum(int(r['n']) for v, r in votes.items() if v[:5] == k),
                   experts[(*k,'E1')]['n'], 'vote support')
    routing = table('routing', 'bank population stratum level arm')
    weights = table('weights', 'bank population stratum level arm expert',
                    [(*k, 'E'+str(i)) for k in routing for i in range(1,5)])
    for k, r in routing.items():
        _check(0 <= int(r['actual_change']) <= int(r['feasible']) <= int(r['n']), "feasibility")
        ratio(r, 'used_fraction', int(r['actual_change']), int(r['feasible']))
        if int(r['n']):
            _check(float(r['mean_movement']) <= float(r['mean_bound']) + ATOL, "average movement bound")
            for field in ('fractional_max_utilisation', 'mean_weight'):
                _equal(sum(float(weights[(*k, 'E'+str(i))][field]) for i in range(1, 5)), 1, field)
    calls = table('call_tables', 'left right population', [(*pair, key) for pair in PAIRS
                  for key in ('eligible', 'calendar', 'breakout', 'both_available', 'replication_breakout')])
    choices = ('short','skip','long')
    for r in calls.values():
        partition(r, 'n', ' '.join(x + '_' + y for x in choices for y in choices))
        partition(r, 'changes', ' '.join(x + '_' + y for x in choices for y in choices if x != y))
        ratio(r, 'change_fraction', int(r['changes']), int(r['n']))
        ratio(r, 'jaccard', int(r['matched']), int(r['union']))
    terms = ('Nj_gate','bank','minus_Aj_gate','total')
    populations = ('eligible', 'calendar', 'breakout', 'replication_breakout')
    sums = table('decomposition', 'population term', [(k, term) for k in populations for term in terms])
    for k in populations:
        if int(sums[k, 'total']['n']):
            _equal(sum(float(sums[k, term]['mean']) for term in terms[:3]), sums[k, 'total']['mean'], 'decomposition')
    return dict(status='pass', checked_rows=counts)
