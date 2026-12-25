"""NumPy reference for the registered Phase 4B contrasts. Use only after key validation."""
import numpy as np
SEEDS=(42,43,44)
YEARS=(365,366,365)
NAMES=("T_off","T_diag","T_all","T_diag_minus_off","row42_excess",
       "column42_excess","pair42_interaction",
       "N_change_off","A_change_off","D1_off","D2_off")+tuple(
       f"T_{e}_{g}" for e in SEEDS for g in SEEDS)
OFF=~np.eye(3,dtype=bool)

def off_mean(m):
    return m[...,OFF].mean(axis=-1)

def contrast(s):
    # Last axes of s are [e, g, X1/X2, A/N]. Optional leading axes.
    A1,N1,A2,N2=(s[...,i,j] for i,j in ((0,0),(0,1),(1,0),(1,1)))
    d1=N1-A1
    d2=N2-A2
    t=d2-d1
    off=off_mean(t)
    diag=np.diagonal(t,axis1=-2,axis2=-1).mean(-1)
    row=t.mean(-1)
    col=t.mean(-2)
    pair=(t[...,0,0]-t[...,0,1:].mean(-1)-t[...,1:,0].mean(-1)
          +t[...,1:,1:].mean((-2,-1)))
    items=[off,diag,t.mean((-2,-1)),diag-off,
           row[...,0]-row[...,1:].mean(-1),col[...,0]-col[...,1:].mean(-1),
           pair,off_mean(N2-N1),off_mean(A2-A1),off_mean(d1),off_mean(d2)]
    items.extend(t[...,i,j] for i in range(3) for j in range(3))
    return np.stack(items,axis=-1)

def sharpe(x,axis):
    sd=x.std(axis=axis,ddof=1)
    good=(sd>0)&(np.ptp(x,axis=axis)>0)&np.isfinite(sd)
    with np.errstate(divide='ignore',invalid='ignore'):
        v=np.sqrt(365.)*x.mean(axis=axis)/sd
    return np.where(good&np.isfinite(v),v,np.nan)

def infer(x):
    # x axes [dates in UTC 2023-01-01..2025-12-31, e, g, X1/X2, A/N].
    x=np.asarray(x)
    if x.shape!=(1096,3,3,2,2) or x.dtype!=np.float64 or not np.isfinite(x).all():
        raise ValueError("invalid daily cube")
    point=contrast(sharpe(x,0))
    def number(v):
        return float(v) if np.isfinite(v) else None
    for L in (7,3,14):
        rng=np.random.default_rng(20261219)
        groups=[]
        for _ in range(50):
            parts=[]
            off=0
            for n in YEARS:
                a=rng.integers(0,n-L+1,size=(100,(n+L-1)//L))
                idx=(a[...,None]+np.arange(L)).reshape(100,-1)[:,:n]
                parts.append(off+idx)
                off+=n
            sh=sharpe(x[np.concatenate(parts,axis=1)],1)
            groups.append(contrast(sh))
        draws=np.concatenate(groups)
        for j,name in enumerate(NAMES):
            v=draws[:,j]
            finite=v[np.isfinite(v)]
            ci=(np.quantile(finite,[.025,.975],method="linear")
                if len(finite) else [np.nan,np.nan])
            yield dict(contrast=name,block_days=L,estimate=number(point[j]),
                       lower=number(ci[0]),upper=number(ci[1]),
                       valid=len(finite),undefined=5000-len(finite),
                       conditional_on_finite=bool(len(finite)!=5000))
