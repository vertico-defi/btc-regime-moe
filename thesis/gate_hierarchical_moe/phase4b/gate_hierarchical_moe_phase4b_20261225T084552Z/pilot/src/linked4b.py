"""Build the registered panel from verified annual accounts, no I/O."""
from dataclasses import dataclass
import numpy as np
from cross_keys import Key, KEYS, INHERITED, SEEDS, FOLDS
import paired4b

DATES=np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]').astype('U10')
PARTS=(slice(0,365),slice(365,731),slice(731,1096))
TOL=2e-10
CONTROL={
    7:(0.05000148515053507,0.4297207195524666),
    3:(0.030255923256195687,0.43221980934921456),
    14:(0.0711238086649926,0.4173399510374167)
}
CONTROL_POINT=0.23184751903258757

@dataclass(frozen=True)
class Annual:
    key: Key
    dates: np.ndarray  # labels in authenticated UTC order (YYYY-MM-DD)
    daily: np.ndarray  # simple daily returns
    extrema: np.ndarray  # low,high,terminal,worst intraday DD,turnover
    origin: str  # '4a' for verified diagonal, '4b' for full annual new path

def assemble(records, *, diagonal=False):
    """Return date-first panel and year-first extrema. No placeholder slots."""
    expected=set(INHERITED if diagonal else KEYS)
    shape=(3,2,2) if diagonal else (3,3,2,2)
    daily=np.full((len(DATES),)+shape,np.nan)
    ext=np.full((3,)+shape+(5,),np.nan)
    for r in records:
        if not isinstance(r,Annual) or not isinstance(r.key,Key) or r.key not in expected:
            raise ValueError('duplicate or unregistered account')
        k=r.key
        if r.origin != ('4a' if k.inherited else '4b'):
            raise ValueError('source does not match registered key')
        band=PARTS[k.fold-1]
        dates=DATES[band]
        if not np.array_equal(dates,np.asarray(r.dates)):
            raise ValueError('invalid UTC labels or ordering')
        paths=np.asarray(r.daily)
        extrema=np.asarray(r.extrema)
        if paths.dtype!=np.float64 or paths.shape!=dates.shape or extrema.dtype!=np.float64 or extrema.shape!=(5,):
            raise ValueError('invalid daily/extrema data types or shapes')
        if not (np.isfinite(paths).all() and np.isfinite(extrema).all()) or np.any(paths<=-1):
            raise ValueError('invalid economic value')
        lo,hi,end,dd,turn=extrema
        wealth=np.r_[1.,np.cumprod(1+paths)]
        dd_daily=(1-wealth/np.maximum.accumulate(wealth)).max()
        if (not 0<lo<=wealth.min()+TOL or hi<wealth.max()-TOL or end<=0 or
            abs(end-wealth[-1])>TOL or not 0<=dd<1 or dd>1-lo/hi+TOL or
            dd+TOL<max(dd_daily,1-lo,1-end/hi) or turn<0 or turn%2!=0):
            raise ValueError('annual accounting mismatch')
        if turn==0 and (np.any(paths) or dd!=0 or lo!=1 or hi!=1 or end!=1):
            raise ValueError('return or risk in idle account')
        slot=(k.coord[0],)+k.coord[2:] if diagonal else k.coord
        daily[(band,)+slot]=paths
        ext[(k.fold-1,)+slot]=extrema
        expected.remove(k)
    if expected or not np.isfinite(daily).all() or not np.isfinite(ext).all():
        raise ValueError('missing annual accounts')
    return daily,ext

def economics(daily,ext):
    """Panel output with linked account dimensions, not averaged seed metrics."""
    if daily.shape[1:]!=ext.shape[1:-1] or ext.shape[-1]!=5 or len(daily)!=1096 or len(ext)!=3:
        raise ValueError('expected assembled data')
    peak=np.ones(daily.shape[1:])
    capital=peak.copy()
    dd=np.zeros_like(peak)
    for annual in ext:
        lo,hi,end,internal,_=np.moveaxis(annual,-1,0)
        dd=np.maximum.reduce((dd,internal,1-capital*lo/peak))
        peak=np.maximum(peak,capital*hi)
        capital=capital*end
    gross=np.prod(1+daily,axis=0)-1
    if not np.allclose(gross,capital-1,atol=TOL,rtol=0):
        raise ValueError('linked terminal mismatch')
    return dict(gross_return=gross,sharpe=paired4b.sharpe(daily,0),
                max_drawdown=dd,turnover=ext[...,4].sum(axis=0))

def check_reference(point,L,lower,upper,valid):
    result=np.array([point,lower,upper],dtype=float)
    if valid!=5000 or not np.allclose(result,[CONTROL_POINT,*CONTROL[L]],rtol=0,atol=1e-10):
        raise ValueError(f'Phase 4A diagonal control failed at {L} days')

def diagonal_calculations(records):
    """Compute diagonal estimates for real data or an isolated synthetic fixture.

    This function does not authenticate the Phase 4A reference. Production
    must call diagonal_control(), which always enforces the registered pins.
    """
    daily,ext=assemble(records,diagonal=True)
    s=economics(daily,ext)['sharpe']
    x=(s[:,1,1]-s[:,1,0])-(s[:,0,1]-s[:,0,0])
    rows=[]
    for L in CONTROL:
        rng=np.random.default_rng(20261219)
        groups=[]
        for _ in range(50):
            parts=[]
            for band in PARTS:
                n=band.stop-band.start
                starts=rng.integers(0,n-L+1,size=(100,(n+L-1)//L))
                idx=(starts[:,:,None]+np.arange(L)).reshape(100,-1)[:,:n]
                parts.append(idx+band.start)
            r=daily[np.hstack(parts)]
            a=paired4b.sharpe(r,1)
            groups.append(((a[:,:,1,1]-a[:,:,1,0])-(a[:,:,0,1]-a[:,:,0,0])).mean(axis=1))
        v=np.concatenate(groups);finite=v[np.isfinite(v)]
        low,high=np.quantile(finite,[.025,.975],method='linear') if len(finite) else (np.nan,np.nan)
        number=lambda q: float(q) if np.isfinite(q) else None
        rows.append(dict(block_days=L,estimate=number(x.mean()),lower=number(low),
                         upper=number(high),valid=len(finite),undefined=len(v)-len(finite),
                         per_seed=[number(v) for v in x]))
    return rows

def diagonal_control(records):
    """Production positive control; always enforce the frozen 4A reference."""
    rows=diagonal_calculations(records)
    for r in rows:
        check_reference(r['estimate'],r['block_days'],r['lower'],r['upper'],r['valid'])
    return rows

def summarize(records):
    """Common keyed panel computation; this is not a production verification.

    Call analyze() for real-data execution to require the frozen 4A control.
    Isolated synthetic rehearsals may call summarize() and separately verify
    their own known expectations without changing any registered threshold.
    """
    daily,ext=assemble(records)
    measures=economics(daily,ext)
    intervals=list(paired4b.infer(daily))
    if len(intervals)!=60 or len({(i['contrast'],i['block_days']) for i in intervals})!=60:
        raise ValueError('invalid interval registry')
    s=measures['sharpe']
    d1=s[:,:,0,1]-s[:,:,0,0]
    d2=s[:,:,1,1]-s[:,:,1,0]
    matrices=dict(D1=d1,D2=d2,T=d2-d1,N_change=s[:,:,1,1]-s[:,:,0,1],
                  A_change=s[:,:,1,0]-s[:,:,0,0])
    return daily,ext,measures,matrices,intervals



def analyze(records):
    """Production evaluation; all inputs must already be receipt-verified.

    The registered real Phase 4A diagonal control is mandatory and cannot be
    disabled through an argument, environment setting, or synthetic mode.
    """
    result=summarize(records)
    controls=[r for r in result[-1] if r['contrast']=='T_diag']
    if len(controls)!=3 or {r['block_days'] for r in controls}!={7,3,14}:
        raise ValueError('incomplete Phase 4A diagonal control registry')
    for rec in controls:
        check_reference(rec['estimate'],rec['block_days'],rec['lower'],rec['upper'],rec['valid'])
    return result
