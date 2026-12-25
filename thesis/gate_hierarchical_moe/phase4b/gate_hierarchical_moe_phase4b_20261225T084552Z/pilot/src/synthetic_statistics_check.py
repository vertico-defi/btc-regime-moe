"""Synthetic-only full registered bootstrap with analytically known zero effects.

The fixture is isolated in memory. Every configuration shares the same
nonconstant returns, so every contrast and every bootstrap draw is exactly zero.
No market observations or production completion receipts are accessed.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import linked4b
from cross_keys import KEYS

def records():
    day=np.arange(1096,dtype=np.int64)
    x=np.where(day%2, -.00007, .0001).astype(np.float64)
    for key in KEYS:
        part=linked4b.PARTS[key.fold-1];d=x[part].copy()
        w=np.r_[1.,np.cumprod(1.+d)]
        peak=np.maximum.accumulate(w)
        extrema=np.array([w.min(),w.max(),w[-1],np.max(1-w/peak),2.],dtype=np.float64)
        yield linked4b.Annual(key,linked4b.DATES[part].copy(),d,extrema,'4a' if key.inherited else '4b')

def run():
    rows=list(records())
    daily,ext,metrics,matrices,intervals=linked4b.summarize(rows)
    if daily.shape!=(1096,3,3,2,2) or ext.shape!=(3,3,3,2,2,5):
        raise AssertionError('synthetic keyed panel shape')
    if len(intervals)!=60:raise AssertionError('synthetic interval count')
    for v in matrices.values():
        if not np.array_equal(v,np.zeros((3,3))):raise AssertionError('synthetic nonzero matrix')
    for row in intervals:
        if (row['estimate'],row['lower'],row['upper'],row['valid'],row['undefined'])!=(0.,0.,0.,5000,0):
            raise AssertionError('synthetic interval mismatch: '+repr(row))
    # Production positive control must not accept synthetic values.
    try:linked4b.check_reference(0.,7,0.,0.,5000)
    except ValueError:pass
    else:raise AssertionError('real positive control unexpectedly accepted synthetic data')
    return {'scope':'synthetic-only','accounts':len(rows),'daily':daily.size,
            'intervals':len(intervals),'known_contrast':0.}
if __name__=='__main__':print(run(),flush=True)
