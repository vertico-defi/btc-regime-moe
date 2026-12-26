"""Additional state and pair diagnostics; never changes a scientific artifact."""
import itertools
import numpy as np


def _loss(p, y):
    p = np.clip(p, 1e-12, 1-1e-12)
    return -(y*np.log(p)+(1-y)*np.log1p(-p))


def pair_addendum(signals, predictions, y):
    s, p, y = np.asarray(signals), np.asarray(predictions), np.asarray(y)
    if s.ndim != 2 or s.shape[1] != 6 or p.shape != s.shape or y.shape != (len(s),):
        raise ValueError('invalid pair axes')
    if not np.isfinite(s).all() or not np.isfinite(p).all() or np.any((p < 0) | (p > 1)) or not np.isin(y, [0, 1]).all():
        raise ValueError('invalid pair data')
    out = []
    for i, j in itertools.combinations(range(6), 2):
        both = (s[:, i] != 0) & (s[:, j] != 0)
        a, b = p[both, i], p[both, j]
        yy = y[both]
        out.append({'expert_i':i+1, 'expert_j':j+1, 'both_active':int(both.sum()),
                    'mean_absolute_probability_difference_all':float(np.mean(np.abs(p[:, i]-p[:, j]))) if len(p) else None,
                    'mean_absolute_probability_difference_both_active':float(np.mean(np.abs(a-b))) if len(a) else None,
                    'both_active_i_log_loss':float(np.mean(_loss(a, yy))) if len(a) else None,
                    'both_active_j_log_loss':float(np.mean(_loss(b, yy))) if len(b) else None,
                    'both_active_i_brier':float(np.mean((a-yy)**2)) if len(a) else None,
                    'both_active_j_brier':float(np.mean((b-yy)**2)) if len(b) else None,
                    'missing_reason':None if len(a) else 'no jointly active observations'})
    return out


def state_addendum(timestamp, signals, predictions, y, posterior, selections, support_fn):
    t, s, p, y, q = map(np.asarray, (timestamp, signals, predictions, y, posterior))
    if t.dtype != np.int64 or t.ndim != 1 or s.shape != (len(t), 6) or p.shape != s.shape or y.shape != (len(t),) or q.shape != (len(t), 6):
        raise ValueError('invalid state axes')
    if not np.isfinite(s).all() or not np.isfinite(p).all() or not np.isfinite(q).all() or np.any((p < 0) | (p > 1)) or not np.isin(y, [0, 1]).all():
        raise ValueError('invalid state data')
    support = support_fn(t, y, q)
    active_support = [support_fn(t, y, q, s[:, j] != 0) for j in range(6)]
    losses = _loss(p, y[:, None]); equal = _loss(p.mean(axis=1), y)
    rows = []
    for k in range(6):
        w = q[:, k]; mass = float(w.sum())
        vals = [float(w @ losses[:, j] / mass) for j in range(6)] if mass else None
        eq = float(w @ equal / mass) if mass else None
        order = sorted(range(6), key=lambda j: (vals[j], j)) if vals is not None else []
        per_window = {}
        for window, ranked in selections.items():
            r = ranked[k]; selected = r['selected_expert']; usable = bool(r['supported'] and support[k]['supported'])
            per_window[window] = {'selection_supported':bool(r['supported']), 'jointly_supported':usable,
                                  'selected_expert':selected if usable else None,
                                  'selected_minus_equal':vals[selected-1]-eq if usable else None,
                                  'evaluation_rank_of_selected':order.index(selected-1)+1 if usable else None}
        rows.append({'state':k, 'support':support[k], 'active_support':[x[k] for x in active_support],
                     'raw_log_loss':vals, 'equal_log_loss':eq, 'evaluation_ranking':[x+1 for x in order],
                     'selection_windows':per_window, 'common_window_support':all(per_window[w]['jointly_supported'] for w in ('short','broad'))})
    return rows
