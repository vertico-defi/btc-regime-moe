"""Independent check of the daily-return panel and 33 paired rows. No market I/O."""
from pathlib import Path
import numpy as np
import pandas as pd

ARMS = "A E1 E2 E3 E4 F K N S U".split()
PAIRS = "N-A N-F N-K N-S N-U N-E1 N-E2 N-E3 N-E4 A-K K-F".split()
SEEDS = [42, 43, 44]
WIDTHS = (7, 3, 14)

def check(daily_path, paired_path):
    d = pd.read_csv(daily_path, float_precision="round_trip")
    dates = pd.date_range("2023-01-01", "2025-12-31")
    day = dates.to_numpy().astype("datetime64[D]").astype("int64")
    idx = pd.MultiIndex.from_product([day, SEEDS, ARMS], names=["day","seed","arm"])
    t = d.set_index(list(idx.names), verify_integrity=True).sort_index()
    if not t.index.equals(idx) or not np.array_equal(
            t["fold"].to_numpy(), np.repeat(dates.year.to_numpy()-2022, 30)):
        raise ValueError("Incomplete, extra or misassigned account-day keys")
    for name in ("quote_start_valid","quote_end_valid"):
        if not t[name].isin([True,False]).all() or t[name].groupby(level="day").nunique().max()!=1:
            raise ValueError("Invalid or inconsistent quote flag")
    for _,v in t.groupby("fold"):
        q = v.groupby(level="day").first()
        if not np.array_equal(q.quote_end_valid.to_numpy()[:-1], q.quote_start_valid.to_numpy()[1:]):
            raise ValueError("Midnight flags disagree within year")
    r = t["return"].to_numpy(dtype=float).reshape(len(day),30)
    if not np.isfinite(r).all() or (r<=-1).any():
        raise ValueError("Invalid daily returns")
    # Use daily frequencies, independently of paired.py's sampled row arrays.
    n = len(day)
    def estimates(freq):
        mu = (freq @ r)/n
        m2 = freq @ (r*r)
        ss = m2-n*mu*mu
        s = np.divide(np.sqrt(365)*mu, np.sqrt(np.maximum(ss,0)/(n-1)),
                      out=np.full_like(mu, np.nan), where=ss>0)
        # Recheck possible near-constant samples without cancellation.
        for i,j in zip(*np.where((m2>0)&(ss<=1e-8*m2))):
            a = np.repeat(r[:,j],freq[i])
            s[i,j] = np.sqrt(365)*a.mean()/a.std(ddof=1) if np.ptp(a)>0 else np.nan
        m = s.reshape(-1,3,10).mean(axis=1)
        return np.stack([m[:,ARMS.index(k.split("-")[0])] -
                         m[:,ARMS.index(k.split("-")[1])] for k in PAIRS],axis=1)
    point = estimates(np.ones((1,n),dtype=np.int64))[0]
    ref = pd.read_csv(paired_path, float_precision="round_trip").set_index(
        ["contrast","block_days"],verify_integrity=True)
    if set(ref.index)!={(k,L) for k in PAIRS for L in WIDTHS}:
        raise ValueError("Unexpected paired table keys")
    for L in WIDTHS:
        rng = np.random.default_rng(20261219)
        draws = []
        for batch in range(50):
            years = []
            for size in (365,366,365):
                lengths = np.minimum(L,size-np.arange(0,size,L))
                start = rng.integers(0,size-L+1,size=(100,len(lengths)))
                delta = np.zeros((100,size+1),dtype=np.int64)
                row = np.arange(100)[:,None]
                np.add.at(delta,(row,start),1)
                np.add.at(delta,(row,start+lengths),-1)
                years.append(delta[:,:-1].cumsum(axis=1))
            draws.append(estimates(np.hstack(years)))
        samples = np.vstack(draws)
        for j,k in enumerate(PAIRS):
            a = samples[:,j]
            valid = a[np.isfinite(a)]
            ci = np.percentile(valid,[2.5,97.5]) if len(valid) else [np.nan,np.nan]
            rr = ref.loc[(k,L),:]
            actual = [rr[c] for c in ("estimate","lower","upper","valid_draws","undefined_draws")]
            np.testing.assert_allclose(np.asarray(actual,float),
                [point[j],*ci,len(valid),5000-len(valid)],rtol=0,atol=2e-10,equal_nan=True,
                err_msg=f"Mismatch in {k} at {L} days")
    return {"days":n,"rows":len(t),"paired_rows":len(ref),"status":"pass"}

def smoke(work):
    # Use a new disposable directory only. E4 is deliberately flat for seed 44.
    import paired
    work = Path(work)
    work.mkdir(parents=True,exist_ok=False)
    days = pd.date_range("2023-01-01","2025-12-31")
    rng = np.random.default_rng(319)
    keys = pd.MultiIndex.from_product([days,SEEDS,ARMS],names=["utc","seed","arm"])
    d = keys.to_frame(index=False)
    d["day"] = d.utc.to_numpy().astype("datetime64[D]").astype("int64")
    d["fold"] = d.utc.dt.year-2022
    d["return"] = rng.normal(0.0001,0.008,len(d))
    d.loc[(d.arm=="E4") & (d.seed==44),"return"] = 0.0
    d["quote_start_valid"] = d["utc"]!=pd.Timestamp("2024-08-03")
    d["quote_end_valid"] = d["utc"]!=pd.Timestamp("2024-08-02")
    daily = work/"daily_returns.csv.gz"
    d.drop(columns="utc").to_csv(daily,index=False,float_format="%.17g")
    paired.compute(pd.read_csv(daily,float_precision="round_trip"),work)
    return check(daily,work/"paired.csv")
