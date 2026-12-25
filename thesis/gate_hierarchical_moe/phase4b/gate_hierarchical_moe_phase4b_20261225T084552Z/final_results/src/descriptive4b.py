"""Deterministic Phase 4B temporal and crossed-seed descriptive summaries.

Input is the fully keyed, verified daily panel assembled by linked4b.  These
statistics share market dates and do not treat seed combinations as new dates.
"""
import numpy as np
import paired4b

SEEDS=(42,43,44)
YEARS=(2023,2024,2025)
PARTS=(slice(0,365),slice(365,731),slice(731,1096))

def _matrices(daily):
    s=paired4b.sharpe(daily,0)
    a1,n1,a2,n2=(s[:,:,i,j] for i,j in ((0,0),(0,1),(1,0),(1,1)))
    return {'D1':n1-a1,'D2':n2-a2,'N_change':n2-n1,
            'A_change':a2-a1,'T':(n2-a2)-(n1-a1)}

def describe(daily):
    """Return matrices, fixed-group summaries and time/seed exclusions.

    NaN is deliberately propagated rather than dropping an undefined Sharpe.
    Caller must serialize non-finite quantities as JSON null with an explicit
    undefined indication; no replacement or seed selection is performed.
    """
    daily=np.asarray(daily)
    if daily.dtype!=np.float64 or daily.shape!=(1096,3,3,2,2) or not np.isfinite(daily).all():
        raise ValueError('invalid keyed daily panel')
    matrices=_matrices(daily); t=matrices['T']
    off=~np.eye(3,dtype=bool);vals=t[off]
    groups={'e42_only':np.asarray([t[0,1],t[0,2]]),
            'g42_only':np.asarray([t[1,0],t[2,0]]),
            'neither42':np.asarray([t[1,2],t[2,1]])}
    year={str(y):_matrices(daily[band]) for y,band in zip(YEARS,PARTS)}
    omit_year={}
    for i,y in enumerate(YEARS):
        omit_year[str(y)]=_matrices(np.concatenate([daily[b] for j,b in enumerate(PARTS) if j!=i]))
    return {'matrices':matrices,'year':year,'omit_year':omit_year,
            'off_diagonal':{'mean':np.mean(vals),'median':np.median(vals),
                            'minimum':np.min(vals),'maximum':np.max(vals),
                            'positive':int(np.sum(vals>0)),'zero':int(np.sum(vals==0)),
                            'negative':int(np.sum(vals<0)),'undefined':int(np.sum(~np.isfinite(vals))),
                            'groups':{name:{'values':v,'mean':np.mean(v),'count':len(v)}
                                      for name,v in groups.items()}},
            'row_means':np.mean(t,axis=1),'column_means':np.mean(t,axis=0),
            'omit_upstream':{str(seed):{'mean':np.mean(np.delete(t,i,axis=0)),'count':6}
                             for i,seed in enumerate(SEEDS)},
            'omit_gate':{str(seed):{'mean':np.mean(np.delete(t,i,axis=1)),'count':6}
                         for i,seed in enumerate(SEEDS)}}
