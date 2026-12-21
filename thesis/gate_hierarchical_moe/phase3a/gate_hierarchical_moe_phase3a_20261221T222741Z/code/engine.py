"""Frozen Phase 1E engine adapter. No fitting and no order-time outcome queries."""
import hashlib
import json
import os
import time
from pathlib import Path
import numpy as np
from simulator import replay

CELLS = ('00','10','01','11')
ARMS = ('P2','Q','QD')
OLD = {'00':'raw','11':'calibrated'}
MODES = {'0':'raw','1':'calibrated'}
COLUMNS = dict(P2=2,Q=3,QD=4)
DAY = 86400000
BASE = 1625097600000
END = 1767225600000
BOUNDS = {1:(1672531200000,1704067200000),2:(1704067200000,1735689600000),3:(1735689600000,END)}

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(4194304), b''):
            h.update(chunk)
    return h.hexdigest()

def clean(x):
    if isinstance(x,dict): return {str(k):clean(v) for k,v in x.items()}
    if isinstance(x,(tuple,list)): return [clean(v) for v in x]
    if isinstance(x,np.ndarray): return clean(x.tolist())
    if isinstance(x,np.generic): return clean(x.item())
    if isinstance(x,Path): return str(x)
    if isinstance(x,float) and not np.isfinite(x): return None
    return x

def put(path,obj,indent=None):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.tmp')
    tmp.write_text(json.dumps(clean(obj),sort_keys=True,allow_nan=False,indent=indent)+'\n')
    os.replace(tmp,path)

def get(path):
    return json.loads(Path(path).read_text())

def load(path):
    with np.load(path,allow_pickle=False) as z:
        return {k:z[k] for k in z.files}

def original(E,f,s,c,a):
    return E/f'runs/fold{f}_seed{s}/{OLD[c]}_{a}'

def params(E,f,s):
    return load(E/f'data/fold{f}_direction.npz'),load(E/f'data/fold{f}_seed{s}_breakout.npz')

def select(d,b,c,a,hi):
    assert c in CELLS and a in ARMS
    assert np.array_equal(d['timestamp'],b['timestamp'])
    n=np.searchsorted(d['timestamp'],hi)
    t=d['timestamp'][:n]
    B=b[MODES[c[0]]][:n].astype(float)
    p=d[MODES[c[1]]][:n,COLUMNS[a]]
    assert len(t)>0 and t.shape==B.shape==p.shape
    assert np.isfinite(B).all() and np.isfinite(p).all()
    assert ((B>=0)&(B<=1)&(p>=0)&(p<=1)).all()
    j=np.column_stack([B*p,B*(1-p),1-B])
    assert j.shape==(n,3) and np.allclose(j.sum(1),1,atol=1e-12,rtol=0)
    zero=d['T'][:n]*d['Z'][:n]==0
    low=d['low'][:n]
    groups=np.where(zero,0,np.where(d['D'][:n],np.where(low,1,2),np.where(low,3,4))).astype(np.int8)
    return t,B,p,groups

def stream_check(tr,d,b,c,a,hi):
    for k,v in zip(('timestamp','B','direction','group'),select(d,b,c,a,hi)):
        assert np.array_equal(tr[k],v), (a,c,'input mismatch',k)
    assert np.all(np.diff(tr['timestamp'])>0)
    assert (tr['timestamp']%60000==0).all()

def make(f,s,c,a,d,b,grid,cutoff,exact,lo,hi,guard_end,pilot=False):
    """grid is restricted to [lo,hi). The prospective year-end guard never moves."""
    started=time.monotonic()
    t,bp,probs,group=select(d,b,c,a,hi)
    assert 0<cutoff<1 and t[0]>=lo and hi<=guard_end<=END and len(grid)==(hi-lo)//100
    decisions={int(x//100):(float(v),float(q)) for x,v,q in zip(t,bp,probs)}
    r=replay(grid,decisions,cutoff,start_slot=lo//100,end_boundary_price=None,
             decimal_direction=exact,grid_origin_ms=0,guard_end_slot=guard_end//100)
    del decisions
    if not r['complete']:
        raise RuntimeError(f"Unresolved path {f,s,c,a} {r.get('reason')} {r.get('error')}")
    return enrich(r,t,bp,probs,group,grid,cutoff,lo,hi,guard_end,f,s,c,a,pilot,started)


def enrich(r, t, bp, probs, group, grid, cutoff, lo, hi, guard_end, fold, seed, cell, arm, pilot, started):
    trades = r['trades']
    events = r['events']
    opens = [e for e in events if e[1] == 'entry']
    closes = [e for e in events if e[1] in ('exit', 'gap_close')]
    assert len(opens) == len(closes) == len(trades) and r['turnover'] == len(opens) + len(closes)
    assert abs(1 + sum((x['pnl'] for x in trades)) - r['equity']) < 1e-08
    marks = {int(k): float(v) for k, v in r['utc_boundary_equity'].items()}
    valid = {int(k): bool(v) for k, v in r['utc_boundary_valid'].items()}
    cash_recovered = []
    for day, okay in valid.items():
        if okay:
            continue
        slot = day * 864000
        holding = [q for q in trades if q['entry_slot'] < slot <= q['exit_slot']]
        if holding:
            raise RuntimeError('unpriced open position at UTC boundary ' + str(day))
        cash = 1 + sum((q['pnl'] for q in trades if q['exit_slot'] < slot))
        assert abs(cash - marks[day]) < 1e-08
        cash_recovered.append(day)
    slots = t // 100
    et = np.array([q['entry_slot'] for q in trades], dtype=np.int64)
    xt = np.array([q['exit_slot'] for q in trades], dtype=np.int64)
    assert len(et) == len(xt) and np.all(et <= xt) and (len(et) < 2 or np.all(et[1:] > xt[:-1]))
    last = np.searchsorted(et, slots, side='right') - 1
    has = last >= 0
    opened = has.copy()
    opened[has] = slots[has] < xt[last[has]]
    position = np.zeros(len(t), dtype=np.int8)
    equity = np.empty(len(t))
    pnl = np.array([q['pnl'] for q in trades])
    cum = np.r_[0, np.cumsum(pnl)]
    ended = np.searchsorted(xt, slots, side='right')
    equity[:] = 1 + cum[ended]
    if opened.any():
        ids = last[opened]
        side = np.array([q['side'] for q in trades], dtype=np.int8)
        price = np.array([q['entry_price'] for q in trades])
        initial = np.array([q['entry_equity'] for q in trades])
        position[opened] = side[ids]
        quote = grid[(t[opened] - lo) // 100]
        assert np.isfinite(quote).all()
        equity[opened] = initial[ids] + side[ids] * initial[ids] / price[ids] * (quote - price[ids])
    just_closed = np.isin(slots, xt)
    scheduled = t + 600200 < guard_end
    flat = (position == 0) & ~just_closed
    action = np.where((bp >= cutoff) & (probs >= 0.55), 1, np.where((bp >= cutoff) & (probs <= 0.45), -1, 0))
    orders = scheduled & flat & (action != 0)
    event_entries = np.array([e[0] for e in opens])
    event_cancels = np.array([e[0] for e in events if e[1] == 'cancel_entry'])
    assert np.array_equal(np.sort(np.r_[event_entries, event_cancels]), np.sort(slots[orders] + 1)), (fold, seed, arm, cell, 'orders mismatch')
    daymarks = sorted(marks)
    daily = []
    for a, b in zip(daymarks, daymarks[1:]):
        assert b == a + 1
        daily.append({'day': a, 'return': marks[b] / marks[a] - 1, 'quote_start_valid': valid[a], 'quote_end_valid': valid[b]})
    gstats = []
    cancel_set = set(event_cancels.tolist())
    for g in range(5):
        q = group == g
        gg = []
        for tr in trades:
            idx = np.searchsorted(slots, tr['entry_slot'] - 1)
            assert idx < len(slots) and slots[idx] == tr['entry_slot'] - 1
            if group[idx] == g:
                gg.append(tr)
        exits = {}
        for reason in ('hit', 'timeout', 'gap'):
            vals = [z for z in gg if z['reason'] == reason]
            exits[reason] = {'count': len(vals), 'account_pnl_sum': sum((z['pnl'] for z in vals)), 'additive_trade_log_return': sum((np.log1p(z['return']) for z in vals if z['return'] > -1))}
        gstats.append({'group': g, 'eligible': int(q.sum()), 'scheduled_allowed': int((q & scheduled).sum()), 'B_pass': int((q & (bp >= cutoff)).sum()), 'direction_pass': int((q & ((probs >= 0.55) | (probs <= 0.45))).sum()), 'both_pass': int((q & (action != 0)).sum()), 'actual_flat_opportunities': int((q & flat & scheduled).sum()), 'orders': int((q & orders).sum()), 'fills': len(gg), 'cancels': int(sum((slots[k] + 1 in cancel_set for k in np.flatnonzero(q & orders)))), 'exposure_decision_minutes': int((q & (position != 0)).sum()), 'exits': exits})
    pending_exit = np.isin(slots + 1, np.array([z['exit_slot'] for z in trades if z['reason'] != 'gap'], dtype=np.int64))
    pending = np.where(orders, 1, np.where(pending_exit, 2, 0)).astype(np.int8)
    trace = dict(timestamp=t,B=bp,direction=probs,position=position,pending=pending,
                 equity=equity,scheduled=scheduled,flat_opportunity=flat,order=orders,group=group)
    r.update(fold=fold,seed=seed,arm=arm,mode=cell,cell=cell,start=lo,end=hi,guard_end=guard_end,
             breakout_mode=MODES[cell[0]],direction_mode=MODES[cell[1]],pilot=bool(pilot),
             daily_returns=daily,cash_recovered_days=cash_recovered,group_stats=gstats,
             decision_count=len(t),elapsed_seconds=time.monotonic()-started)
    return r,trace

def save(dest,r,tr,fingerprint):
    dest.mkdir(exist_ok=True,parents=True)
    tmp=dest/'trace.tmp.npz'
    np.savez_compressed(tmp,**tr)
    path=dest/'decision_trace.npz'
    os.replace(tmp,path)
    r.update(frozen_sha256=fingerprint,trace_sha256=sha(path))
    put(dest/'COMPLETE.json',r)
    put(dest/'COMMIT.json',dict(account_sha256=sha(dest/'COMPLETE.json'),input_hash=fingerprint))

def read_path(dest,key,fingerprint=None):
    f,s,c,a=key
    if fingerprint:
        ck=get(dest/'COMMIT.json')
        assert ck['input_hash']==fingerprint and ck['account_sha256']==sha(dest/'COMPLETE.json')
    r=get(dest/'COMPLETE.json')
    assert r['complete'] and [r[k] for k in ('fold','seed','arm')]==[f,s,a]
    if fingerprint:
        assert r['frozen_sha256']==fingerprint and r['trace_sha256']==sha(dest/'decision_trace.npz')
        assert (r['cell'],r['breakout_mode'],r['direction_mode'])==(c,MODES[c[0]],MODES[c[1]])
    else:
        assert r['mode']==OLD[c] and not r['pilot']
    return r,load(dest/'decision_trace.npz')

def measure(r,c):
    daily=np.array([v['return'] for v in r['daily_returns']])
    p=np.r_[1.,np.cumprod(1+daily)]
    return dict(fold=r['fold'],seed=r['seed'],arm=r['arm'],cell=c,
                gross_return=float(p[-1]-1),sharpe=sharpe(daily),
                max_drawdown_fine=r['maximum_drawdown'],max_drawdown_daily=dd(p),
                turnover=r['turnover'],trades=len(r['trades']),min_equity=r['minimum_equity'],
                max_equity=r['maximum_equity'],end_equity=r['equity'],
                cash_recovered_count=len(r['cash_recovered_days']))

def sharpe(x):
    return float(np.sqrt(365)*x.mean()/x.std(ddof=1)) if len(x)>1 and x.std(ddof=1)>0 else np.nan

def dd(p):
    return float((1-p/np.maximum.accumulate(p)).max())

def linked(annual,daily):
    import pandas as pd
    results=[]
    for (s,c,a),q in annual.groupby(['seed','cell','arm']):
        v=daily[(daily.seed==s)&(daily.cell==c)&(daily.arm==a)].sort_values('day')
        r=v['return'].to_numpy()
        assert len(r)==1096 and np.all(np.diff(v.day)==1) and sorted(q.fold)==[1,2,3]
        peak=wealth=1.
        fine=0.
        for b in q.sort_values('fold').itertuples():
            fine=max(fine,b.max_drawdown_fine,1-wealth*b.min_equity/peak)
            peak=max(peak,wealth*b.max_equity)
            wealth*=b.end_equity
        p=np.r_[1.,np.cumprod(1+r)]
        assert abs(wealth-p[-1])<2e-10
        results.append(dict(seed=s,cell=c,arm=a,gross_return=p[-1]-1,sharpe=sharpe(r),
                            max_drawdown_fine=fine,max_drawdown_daily=dd(p),turnover=q.turnover.sum()))
    return pd.DataFrame(results)
