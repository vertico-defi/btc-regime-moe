"""Read-only Phase 4A → 4B B1 inputs, with no training or production entry point.

Call under the local guard after checking the predecessor science receipt.
Pass forecast_commit_sha256 from that receipt's files[relative COMMIT.json].
Supply an authenticated, physically bounded training_labels callable. This module
never opens a raw label file. The caller must audit source lineage, scalers,
first-hit masks, model weights, adoption history and Torch parity independently.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from contextlib import contextmanager
import hashlib
import json
import numpy as np
from cross_keys import Key

DESIGN = '4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37'
P3A = 'c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8'
PURGE = 600200
E_ROWS = {1: 516535, 2: 506530, 3: 522725}
# (observed upper, observed lower), in B_fit, B_validation, C order
COUNTS = {1: ((4115,4352),(270,297),(2268,2625)),
          2: ((1015,1198),(647,639),(1120,1201)),
          3: ((4174,4555),(255,249),(3464,3773))}


@dataclass(frozen=True)
class Slice:
    t: np.ndarray
    X: np.ndarray
    H: np.ndarray
    z: np.ndarray
    P: np.ndarray
    y: np.ndarray

    def fit_tuple(self):
        """4A train/validation order. Never fit a gate on C."""
        return self.H, self.y, self.z


@dataclass(frozen=True)
class Evaluation:
    t: np.ndarray
    X: np.ndarray
    H: np.ndarray
    z: np.ndarray
    P: np.ndarray
    b: np.ndarray
    w_ref: np.ndarray
    p_ref: np.ndarray


def _check(ok, reason):
    if not ok:
        raise ValueError('input_bridge: ' + reason)


def _ms(y, m=1):
    return int(datetime(y,m,1,tzinfo=timezone.utc).timestamp()) * 1000


@contextmanager
def _checked(path, expected):
    path = Path(path).absolute()
    _check(path.resolve(strict=True) == path and path.is_file(), 'unsafe source path')
    with path.open('rb') as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1048576), b''):
            h.update(block)
        _check(h.hexdigest() == expected, 'SHA-256 mismatch ' + path.name)
        f.seek(0)
        yield f


def _json(path, expected):
    with _checked(path, expected) as f:
        return json.load(f)


@contextmanager
def _npz(path, expected):
    with _checked(path, expected) as f, np.load(f, allow_pickle=False) as arrays:
        _check(len(arrays.files) == len(set(arrays.files)), 'duplicate array name')
        yield arrays


def _f64(x, shape, prob=False):
    a = np.ascontiguousarray(x)
    _check(a.dtype == np.float64 and a.shape == shape and np.isfinite(a).all(),
           'expected finite float64 ' + str(shape))
    if prob:
        _check(np.all((a >= 0) & (a <= 1)), 'probability outside [0,1]')
    return a


def _time(t, lo, hi):
    _check(t.dtype == np.int64 and t.ndim == 1 and len(t) and
           lo <= t[0] <= t[-1] < hi and np.all(t[1:] > t[:-1]) and
           not np.any(t % 60000), 'invalid minute timestamps')


def _scale(x, sc):
    n, d = x.shape
    x = _f64(x, (n,d))
    mean, sd = (_f64(np.asarray(sc[k]), (d,)) for k in ('mean','sd'))
    const = np.asarray(sc['constant'])
    _check(const.dtype == bool and (sd >= 0).all() and np.array_equal(const, sd == 0),
           'invalid frozen scaler')
    result = (x - mean) / np.where(const, 1., sd)
    result[:,const] = 0.
    return _f64(result, (n,d))


def _header(root, key, pin):
    _check(isinstance(key, Key) and key.fold in COUNTS and key.e in (42,43,44)
           and key.year == 2022 + key.fold and key.condition in ('X1','X2')
           and key.arm in ('A','N'), 'bad key')
    cell = f'fold{key.fold}_seed{key.e}'
    design = _json(root/'DESIGN_FROZEN.json', DESIGN)
    receipt = _json(root/'forecasts'/cell/'COMMIT.json', pin)
    s = receipt['spec']
    fp = hashlib.sha256(json.dumps(s,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    months = {f'{key.year}-{m:02}' for m in range(1,13)}
    _check(receipt['status']=='pass' and receipt['E_labels_accessed'] is False
           and receipt['fingerprint']==fp and receipt['rows']==E_ROWS[key.fold]
           and (s['design_sha256'],s['fold'],s['seed']) == (DESIGN,key.fold,key.e)
           and s['feature_months']=={m:design['feature_months'][m] for m in months},
           'invalid forecast receipt or wrong upstream seed')
    sc = _json(root/'models'/f'fold{key.fold}_scalers.json', s['scaler_sha256'])
    _check((sc['fold'],sc['design'])==(key.fold,DESIGN), 'wrong scalers')
    return cell, design['feature_months'], receipt, sc['scalers']


def _features(root, key, hashes, sc, evaluation):
    # The transformations are rowwise with frozen A-fit parameters. Only August
    # through December are needed for B/C. Keep matrix order from 4A exactly.
    year = key.year if evaluation else key.year - 1
    chunks = []
    for m in range(1 if evaluation else 8, 13):
        name = f'{year}-{m:02}'
        with _npz(root/'features'/(name+'.npz'), hashes[name]) as z:
            t = z['selected_timestamp']
            _time(t, _ms(year,m), _ms(year+(m==12),m%12+1))
            n = len(t)
            raw = _f64(z[f'X_fold{key.fold}'], (n,9))
            h = _f64(z[f'h_fold{key.fold}'], (n,5))
            _check(np.array_equal(raw[:,4:],h), 'inherited context mismatch')
            x = _scale(raw, sc['base'])
            u = _scale(_f64(z['U'],(n,8)), sc['price'])
            l = _scale(_f64(z['L'],(n,8)), sc['l1'])
            H = np.column_stack((h,u) if key.condition=='X1' else (h,u,l))
            chunks.append((t,np.column_stack((x,u)),H))
    return tuple(np.concatenate(a, axis=0) for a in zip(*chunks))


def _bank(z, P, n):
    z, P = _f64(z,(n,4)), _f64(P,(n,4),True)
    # Numerical consistency only. The separate Torch parity check must be exact.
    approx = np.exp(-np.logaddexp(0.,-z))
    _check(np.allclose(approx,P,rtol=0.,atol=1e-12), 'logit/probability mismatch')
    return z, P


def _data_hash(*arrays):
    # Replicates training4a.data_hash including the original JSON separators.
    h = hashlib.sha256()
    for a in arrays:
        a = np.ascontiguousarray(a)
        h.update(str(a.dtype).encode())
        h.update(json.dumps(a.shape).encode())
        h.update(memoryview(a).cast('B'))
    return h.hexdigest()


def _split(key, t, X, H, labels, bc):
    year = key.year - 1
    lo, cut, end = _ms(year,8), _ms(year,11), _ms(year+1)
    mid = lo + (cut-lo)*85//100
    _time(t,lo,end)
    times, obs, cls = (labels[k] for k in ('timestamp','observed','outcome'))
    n = len(times)
    _check(times.dtype==np.int64 and np.array_equal(times, t[t+PURGE < end])
           and obs.shape==(n,) and obs.dtype==bool and cls.shape==(n,)
           and np.isin(cls[obs],[0,1,2]).all(), 'label clock or observability')
    out = {}
    ranges = (('B_fit',lo,mid), ('B_validation',mid,cut), ('C',cut,end))
    for (name,start,stop), counts in zip(ranges,COUNTS[key.fold]):
        take = (times>=start) & (times+PURGE<stop) & obs & np.isin(cls,[1,2])
        rows = np.flatnonzero(take)  # label clock is a verified prefix of t
        y = (cls[take]==1).astype(np.float64)
        _check((int(y.sum()),len(y)-int(y.sum())) == counts, 'class support '+name)
        keys = bc['t_'+name]
        _check(keys.dtype==np.int64 and np.array_equal(keys,t[rows]), 'B1 keys '+name)
        z,P = _bank(bc['z_'+name],bc['p_'+name],len(keys))
        out[name] = Slice(keys,X[rows],H[rows],z,P,y)
    return out


def load_training(root4a, key, *, forecast_commit_sha256, labels_reader):
    """Return {'B_fit': Slice, 'B_validation': Slice, 'C': Slice} with no E data reads."""
    root = Path(root4a)
    cell, months, receipt, sc = _header(root,key,forecast_commit_sha256)
    s = receipt['spec']
    base = root/'models'/cell
    stream = base/'streams'/'B1'
    marker = _json(stream/'COMMIT.json', s['expert_stream_commits']['B1'])
    refs = {f'E{i}':s['model_commits'][f'X1|E{i}'] for i in range(1,5)}
    _check(marker['status']=='pass' and marker['spec']==dict(
        design_sha256=DESIGN, scaler_sha256=s['scaler_sha256'], fold=key.fold,
        seed=key.e, bank='B1', condition='X1', expert_commits=refs), 'B1 provenance')
    t,X,H = _features(root,key,months,sc,False)
    hi = _ms(key.year)
    labels = labels_reader(t,_ms(key.year-1,8),hi,hi)
    with _npz(stream/'BC.npz',marker['sha256']) as bc:
        slices = _split(key,t,X,H,labels,bc)
    tag = key.condition+'|'+key.arm
    gate = _json(base/key.condition/key.arm/'COMMIT.json', s['model_commits'][tag])
    ident = gate['ident']
    _check(gate['status']=='selected' and all(ident[k]==v for k,v in dict(
        design=DESIGN,scaler=s['scaler_sha256'],fold=key.fold,seed=key.e,
        condition=key.condition,model=key.arm).items()), 'wrong gate provenance')
    for split, field in (('B_fit','training_sha256'),('B_validation','validation_sha256')):
        part = slices[split]
        _check(_data_hash(*part.fit_tuple(),part.t)==ident[field], 'input digest '+field)
    return slices


def load_evaluation(root4a, key, *, forecast_commit_sha256, root3a):
    """Use only the original full 4A E clocks and the matched 3A breakout stream.

    w_ref and p_ref are inherited diagonal controls, NEVER off-diagonal forecasts.
    """
    root = Path(root4a)
    cell, months, receipt, sc = _header(root,key,forecast_commit_sha256)
    t,X,H = _features(root,key,months,sc,True)
    n = len(t)
    _check(n==E_ROWS[key.fold], 'wrong E support')
    ref = Path(root3a)
    path = f'data/{cell}_E.npz'
    pin = _json(ref/'CONFIG_FROZEN.json',P3A)['artifact_sha256'][path]
    _check(pin==receipt['spec']['baseline_stream_sha256'], 'wrong 3A stream')
    with _npz(ref/path,pin) as a:
        _check(a['timestamp'].dtype==np.int64 and np.array_equal(a['timestamp'],t)
               and np.array_equal(a['h'],H[:,:5]), '3A support or contexts')
        b = _f64(a['B'],(n,),True)
    with _npz(root/'forecasts'/cell/'E.npz',receipt['E_sha256']) as a:
        _check(a['timestamp'].dtype==np.int64 and np.array_equal(a['timestamp'],t)
               and np.array_equal(a['B'],b), '4A support or breakout')
        z,P = _bank(a['z_B1'],a['P_B1'],n)
        suffix = key.condition+'_'+key.arm
        w = _f64(a['w_'+suffix],(n,4),True)
        p = _f64(a['p_'+suffix],(n,),True)
        _check(np.allclose(w.sum(axis=1),1.,rtol=0,atol=1e-12)
               and np.array_equal((P*w).sum(axis=1),p), 'inherited mixture mismatch')
    return Evaluation(t,X,H,z,P,b,w,p)
