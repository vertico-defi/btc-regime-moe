"""Verify original records against the grid, run the common-clock pilot, then the hybrid paths."""
from pathlib import Path
import os, resource, time, gc, json
import numpy as np
import pandas as pd
import engine as en
from engine import ARMS,CELLS,OLD,BOUNDS,DAY,sha,put,get
from verify import verify_account
from provenance import close
from inputs_f import labels_for
from attribution import Attribution
from paired import SEEDS

def year_grid(path,f):
    lo,hi=BOUNDS[f]
    return np.memmap(path,mode='r',dtype='float64',offset=(lo-en.BASE)//100*8,
                     shape=((hi-lo)//100,))

def compare_archive(r,c,tables):
    days,groups,annual=tables
    row=en.measure(r,c)
    key=(r['fold'],r['seed'],r['arm'],c)
    d=days.loc[key].sort_values('day')
    for k in ('day','return','quote_start_valid','quote_end_valid'):
        x=[v[k] for v in r['daily_returns']]
        if k=='return': close(x,d[k])
        else: assert np.array_equal(x,d[k]),(key,k)
    for k in ('gross_return','sharpe','max_drawdown_fine','turnover','trades','min_equity',
              'max_equity','end_equity','cash_recovered_count'):
        close(row[k],annual.loc[key,k])
    for g in r['group_stats']:
        ref=groups.loc[key+(g['group'],)]
        for k,v in g.items():
            if k=='exits':
                for cause,fields in v.items():
                    for field,value in fields.items(): close(value,ref[cause+'_'+field])
            elif k!='group': assert v==ref[k],(key,k,v,ref[k])

def verify_old(work,E,grid_path,exact,cuts,tables,status):
    checks=[]
    for f,(lo,hi) in BOUNDS.items():
        grid=year_grid(grid_path,f)
        for s in SEEDS:
            d,b=en.params(E,f,s)
            for c in OLD:
                for a in ARMS:
                    k=f,s,c,a
                    r,tr=en.read_path(en.original(E,*k),k)
                    assert (r['start'],r['end'])==(lo,hi)
                    en.stream_check(tr,d,b,c,a,hi)
                    compare_archive(r,c,tables)
                    check=verify_account(r,tr,grid,cuts[f,s],exact)
                    checks.append(dict(fold=f,seed=s,cell=c,arm=a,**check))
                    put(work/'old_paths_progress.json',checks)
                    status('checking_originals',verified=len(checks),expected=54,key=k)
                    del tr,r
            del d,b
        del grid
    assert len(checks)==54
    pd.DataFrame(checks).to_csv(work/'review/original_reconciliation.csv',index=False)

def same_account(r,tr,r2,tr2):
    for k in ('trades','events','daily_returns','turnover','equity','minimum_equity',
              'maximum_equity','group_stats','cash_recovered_days'):
        assert en.clean(r[k])==en.clean(r2[k]),k
    assert set(tr)==set(tr2)
    for k in tr:
        assert np.array_equal(tr[k],tr2[k]),k

def old_prefix(E,k,r,tr,hi):
    old,t=en.read_path(en.original(E,*k),k)
    assert r['guard_end']==old['end']
    n=np.searchsorted(t['timestamp'],hi)
    for col in t:
        assert np.array_equal(t[col][:n],tr[col]),(col,k)
    assert [v for v in old['trades'] if v['entry_slot']<hi//100]==en.clean(r['trades']),k
    assert [v for v in old['events'] if v[0]<hi//100]==en.clean(r['events']),k
    close([x['return'] for x in old['daily_returns'][:len(r['daily_returns'])]],
          [x['return'] for x in r['daily_returns']])
    close(old['utc_boundary_equity'][str(hi//DAY)],r['equity'])

def resume_trial(dest,key,args,reference,fingerprint,interrupt=True):
    """The interrupted unit has a finished trace but lacks an atomic commit marker."""
    dest.mkdir(exist_ok=True,parents=True)
    if interrupt and not (dest/'COMMIT.json').exists():
        try:
            np.savez_compressed(dest/'decision_trace.npz',**reference[1])
            (dest/'COMPLETE.json.tmp').write_bytes(b'{"uncommitted":')
            raise InterruptedError('Controlled test at trace commit')
        except InterruptedError:
            assert not (dest/'COMMIT.json').exists()
    if not (dest/'COMMIT.json').exists():
        r,tr=en.make(*args,pilot=True)
        en.save(dest,r,tr,fingerprint)
    loaded=en.read_path(dest,key,fingerprint)
    same_account(*reference,*loaded)

def pilot(work,E,grid_path,exact,cuts,fingerprint,status):
    f,s=1,42
    lo,guard=BOUNDS[f]
    d,b=en.params(E,f,s)
    grid=year_grid(grid_path,f)
    cutoff=cuts[f,s]
    # Choose the earliest sufficiently active prefix with no potential late instructions.
    # This chooses a test boundary only. The annual production clock is never truncated.
    t=d['timestamp']
    can=np.maximum(b['raw'].astype(float),b['calibrated'].astype(float))>=cutoff
    hi=None
    for day in range(3,366):
        boundary=lo+day*DAY
        if can[(t>=boundary-660000)&(t<boundary)].any():continue
        if not np.isfinite(grid[(boundary-lo)//100]):continue
        enough=True
        for c in CELLS:
            for a in ARMS:
                _,B,p,_=en.select(d,b,c,a,boundary)
                enough &= bool(((B>=cutoff)&((p>=.55)|(p<=.45))).any())
        if enough:
            hi=boundary
            break
    if hi is None:raise ValueError('No common flat pilot boundary available')
    grid=grid[:(hi-lo)//100]
    checks=[]
    for c in CELLS:
        for a in ARMS:
            k=(f,s,c,a)
            args=(*k,d,b,grid,cutoff,exact,lo,hi,guard)
            r,tr=en.make(*args,pilot=True)
            assert len(r['trades'])>0,k
            en.stream_check(tr,d,b,c,a,hi)
            check=verify_account(r,tr,grid,cutoff,exact)
            if c in OLD: old_prefix(E,k,r,tr,hi)
            dest=work/'pilot'/f'{c}_{a}'
            # An inexpensive path restart is the production recovery policy.
            if (c,a)==('10','P2'):
                resume_trial(work/'pilot'/'interrupted',k,args,(r,tr),fingerprint)
            en.save(dest,r,tr,fingerprint)
            same_account(r,tr,*en.read_path(dest,k,fingerprint))
            checks.append(dict(arm=a,cell=c,old_prefix_matched=c in OLD,**check))
            status('pilot',verified=len(checks),expected=12,key=k)
    assert len(checks)==12
    put(work/'review/pilot_check.json',dict(status='pass',paths=checks,start=lo,end=hi,
        guard_end=guard,fold=f,seed=s,interruption='10/P2 restarted from incomplete trace and matched'),2)

def dest_for(work,k):
    f,s,c,a=k
    return work/f'runs/fold{f}_seed{s}/{c}_{a}'

def produce(work,E,grid_path,exact,cuts,fingerprint,status):
    checks=[]
    duration=[]
    for f,(lo,hi) in BOUNDS.items():
        grid=year_grid(grid_path,f)
        for s in SEEDS:
            d,b=en.params(E,f,s)
            for c in ('10','01'):
                for a in ARMS:
                    k=(f,s,c,a)
                    dest=dest_for(work,k)
                    cached=(dest/'COMMIT.json').is_file()
                    tic=time.monotonic()
                    if not cached:
                        status('replay_start',key=k,completed=len(checks),expected=54)
                        r,tr=en.make(*k,d,b,grid,cuts[f,s],exact,lo,hi,hi)
                        en.stream_check(tr,d,b,c,a,hi)
                        verify_account(r,tr,grid,cuts[f,s],exact)
                        en.save(dest,r,tr,fingerprint)
                        del r,tr
                    r,tr=en.read_path(dest,k,fingerprint)
                    assert (r['start'],r['end'])==(lo,hi) and not r['pilot']
                    en.stream_check(tr,d,b,c,a,hi)
                    check=verify_account(r,tr,grid,cuts[f,s],exact)
                    elapsed=time.monotonic()-tic
                    checks.append(dict(fold=f,seed=s,cell=c,arm=a,**check,
                           elapsed_seconds=r['elapsed_seconds'],origins_per_second=len(tr['B'])/r['elapsed_seconds']))
                    if not cached: duration.append(elapsed)
                    put(work/'hybrid_progress.json',checks)
                    status('replay_verified',completed=len(checks),expected=54,key=k,reused_checkpoint=cached,
                           wall_seconds=elapsed,eta_seconds=np.mean(duration)*(54-len(checks)) if duration else None,
                           max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
                    del r,tr
            del d,b
        del grid
    assert len(checks)==54
    pd.DataFrame(checks).to_csv(work/'review/hybrid_reconciliation.csv',index=False)

def evaluate(work,E,A,cuts,fingerprint,status):
    out=work/'review'
    daily=[]
    annual=[]
    m=Attribution(out)
    for f in BOUNDS:
        for s in SEEDS:
            d,b=en.params(E,f,s)
            labels,observed=labels_for(A,d['timestamp'])
            for c in CELLS:
                ac,tr={},{}
                for a in ARMS:
                    k=f,s,c,a
                    if c in OLD:r,t=en.read_path(en.original(E,*k),k)
                    else:r,t=en.read_path(dest_for(work,k),k,fingerprint)
                    en.stream_check(t,d,b,c,a,BOUNDS[f][1])
                    annual.append(en.measure(r,c))
                    daily.extend(dict(fold=f,seed=s,cell=c,arm=a,**v) for v in r['daily_returns'])
                    ac[a],tr[a]=r,t
                m.add(f,s,c,ac,tr,cuts[f,s],labels,observed)
                status('trade_matching',completed=len(annual),expected=108)
                del ac,tr,r,t
            del d,b
            gc.collect()
    m.finish()
    day=pd.DataFrame(daily)
    ann=pd.DataFrame(annual)
    assert len(day)==39456 and len(ann)==108
    link=en.linked(ann,day)
    assert len(link)==36
    day.to_csv(out/'daily_returns.csv.gz',index=False,float_format='%.17g')
    for name,q in [('annual',ann),('linked',link)]:
        q.to_csv(out/(name+'_metrics.csv'),index=False,float_format='%.17g')
        q.groupby((['fold'] if name=='annual' else [])+['cell','arm'])[['gross_return','sharpe','max_drawdown_fine','max_drawdown_daily','turnover']].agg(lambda v:v.mean(skipna=False)).to_csv(out/(name+'_means.csv'))
    from paired import compute
    compute(day,out)
    from report_f import write_report
    write_report(out)

