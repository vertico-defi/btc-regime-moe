"""Pure Phase 5A account adapter. No scheduling, file access or receipt writes.

Caller must first verify the source hashes, keys, gate forecasts, global clock,
monthly prices and the worker guard. Reuse a single physically bounded grid for
one fold at a time. Never pass an unbounded memmap. Source commit authentication
(including the account.npz digest) remains the private runner's responsibility.
"""
from datetime import datetime, timezone
from hashlib import sha256
import json
import numpy as np
from registry6a import Key
import json
from pathlib import Path
import scope6a

DAY = 86400000
STOP = 1767225600000
TOL = 2e-10
CLOCK_LENGTH = (516535, 506530, 522725)
TRACE = ('available','calls','orders','equity','position','pending','scheduled')
FIELDS = TRACE + ('trades','entry_price','exit_price','midnight','midnight_quote','daily','extrema')
TRADE = np.dtype([('index','i8'),('entry','i8'),('exit','i8'),('side','i1'),
                  ('reason','U7'),('ret','f8'),('gap_ms','i8')])

def _require(ok, msg):
    if not ok:
        raise ValueError('Phase 6A replay: ' + msg)

def _same(x, y, msg):
    _require(np.array_equal(x, y), msg)

def _close(x, y, msg):
    _require(np.shape(x) == np.shape(y) and np.isfinite(x).all()
             and np.isfinite(y).all() and np.allclose(x,y,rtol=0.,atol=TOL), msg)

def _bounds(key, pilot_days):
    _require(isinstance(key,Key) and key.fold in (1,2,3) and key.year == 2022 + key.fold,
             'unknown fold')
    def start(y):
        return int(datetime(y,1,1,tzinfo=timezone.utc).timestamp()) * 1000
    lo, guard = start(key.year), start(key.year+1)
    if pilot_days is not None:
        _require(type(pilot_days) is int and key.fold==1 and key.seed==42
                 and 7 <= pilot_days < (guard-lo)//DAY, 'pilot identity or days')
    end = guard if pilot_days is None else lo + pilot_days*DAY
    _require(lo < end <= guard <= STOP, 'historical boundary')
    return lo,end,guard

def _inputs(key,t,b,p,grid,pilot_days):
    lo,end,guard = _bounds(key,pilot_days)
    _require(isinstance(t,np.ndarray) and t.dtype==np.int64
             and t.shape==((json.loads((scope6a.ROOT/'FIXTURE_CALENDAR.json').read_text())['evaluation_rows'][str(key.fold)] if scope6a.fixture(scope6a.ROOT) else CLOCK_LENGTH[key.fold-1]),) and np.all((t>=lo)&(t<guard))
             and np.all(t%60000==0) and np.all(np.diff(t)>0), 'full E timestamp vector')
    for v in (b,p):
        _require(isinstance(v,np.ndarray) and v.dtype==np.float64 and v.shape==t.shape
                 and np.all((v>=0)&(v<=1)), 'full E probability vector')
    _require(isinstance(grid,np.ndarray) and grid.dtype==np.float64
             and grid.shape==((end-lo)//100,), 'bounded grid')
    n = int(np.searchsorted(t,end))
    _require(n>0, 'empty decision clock')
    return lo,end,guard,t[:n],b[:n],p[:n]

def _check_path(grid,lo,row,exact):
    """Review only submitted trade spans, without rerunning an annual policy."""
    i,j = (int(row[k])-lo for k in ('entry','exit'))
    i //= 100
    j //= 100
    gap = int(row['gap_ms'])//100
    start = j-gap  # gap start, or actual fill
    _require(i < start <= i+6001 and start<=j, 'invalid holding period')
    if gap:
        _require(row['reason']=='gap' and not np.any(
            np.isfinite(grid[start:j]) & (grid[start:j]>0)), 'gap recovery')
    else:
        _require(row['reason'] in ('timeout','hit'), 'exit type')
    # Price at start-1 can trigger an exit. A missing mark at start can
    # instead be the first event. For both, forbid any earlier trigger.
    path = grid[i:start]
    _require(np.all(np.isfinite(path)&(path>0)), 'unreported price gap')
    a = float(path[0])
    low,high = a*.995,a*1.005
    vals = path[1:]
    tol = 8*np.finfo(float).eps*np.maximum(vals,a)
    hit = (vals<low)|(vals>high)
    for k in np.flatnonzero((abs(vals-low)<=tol)|(abs(vals-high)<=tol)):
        d = exact(lo+100*i,lo+100*(i+1+int(k)))
        _require(d in (-1,0,1), 'decimal fallback')
        hit[k] = (d!=0)
    _require(not hit[:-1].any(), 'late exit after first hit')
    if not gap:
        trigger = 'hit' if len(hit) and hit[-1] else 'timeout'
        _require(row['reason']==trigger and (trigger=='hit' or j==i+6001),
                 'first-hit/timeout mismatch')
    return path

def validate(key,t,b,p,grid,exact,out,*,pilot_days=None):
    """Reconstruct decisions, state, ledger and extrema on the bounded grid."""
    lo,end,guard,t,b,p = _inputs(key,t,b,p,grid,pilot_days)
    n = len(t)
    days = (end-lo)//DAY
    _require(set(out) in (set(FIELDS),set(FIELDS)|{'terminal'}), 'account schema')
    tr = out['trades']
    _require(tr.ndim==1 and tr.dtype==TRADE, 'trade schema')
    for k in FIELDS:
        if k=='trades':
            continue
        dtype = 'bool' if k in ('available','orders','scheduled','midnight_quote') else (
            'i1' if k in ('position','pending','calls') else 'f8')
        size = {'daily':days,'extrema':5,'midnight':days+1,'midnight_quote':days+1,
                'entry_price':len(tr),'exit_price':len(tr)}.get(k,n)
        _require(out[k].shape==(size,) and out[k].dtype==np.dtype(dtype), 'schema '+k)
    scheduled = t+600200 < guard
    calls = np.where(scheduled & (b>=.2),np.where(p>=.55,1,np.where(p<=.45,-1,0)),0)
    _same(out['scheduled'],scheduled,'year guard')
    _same(out['calls'],calls,'p20 forecast mismatch')
    entry,exit_,idx,side = (tr[s] for s in ('entry','exit','index','side'))
    _require(np.all((idx>=0)&(idx<n)) and np.all(np.diff(idx)>0)
             and np.all((exit_>entry)&(exit_<end)) and np.all(exit_%100==0)
             and np.all((tr['gap_ms']>=0)&(tr['gap_ms']%100==0))
             and np.all(t[idx[1:]]>exit_[:-1]), 'trade timing or overlap')
    _same(entry,t[idx]+100,'entry latency')
    _same(side,calls[idx],'entry side')
    _require(np.all(abs(side.astype(int))==1), 'neutral trade')
    opens,closes = (grid[(times-lo)//100] for times in (entry,exit_))
    for k,v in (('entry_price',opens),('exit_price',closes)):
        _require(np.all(np.isfinite(v)&(v>0)),k)
        _same(out[k],v,k)
    _close(tr['ret'],side*(closes/opens-1),'realized returns')
    low = high = 1.
    dd = 0.
    account = np.ones(len(tr)+1)
    for r,row in enumerate(tr):
        path = _check_path(grid,lo,row,exact)
        qty = side[r]*account[r]/opens[r]
        marks = account[r]+qty*(np.append(path,closes[r])-opens[r])
        _require(np.isfinite(marks).all() and marks.min()>0,'bad mark')
        peak = np.maximum(high,np.maximum.accumulate(marks))
        dd = max(dd,float((1.-marks/peak).max()))
        high,low = float(peak[-1]),min(low,float(marks.min()))
        account[r+1] = marks[-1]
    cash = account[-1]
    _close(out['extrema'],[low,high,cash,dd,2*len(tr)],'fine-grid extrema')
    _require(out['extrema'][4]==2*len(tr), 'turnover')
    _close(np.prod(1+tr['ret']),cash,'ledger compounding')
    if 'terminal' in out:
        _close(out['terminal'],cash,'terminal')
    def marks(times):
        done = np.searchsorted(exit_,times,side='right')
        held = np.searchsorted(entry,times,side='right')>done
        active = done[held]
        pos = np.zeros(len(times),'i1')
        pos[held] = side[active]
        vals = account[done]
        q = grid[(times[held]-lo)//100]
        _require(np.all(np.isfinite(q)&(q>0)), 'held mark missing')
        vals[held] *= 1 + pos[held]*(q/opens[active]-1)
        return pos,vals
    pos,eq = marks(t)
    _same(out['position'],pos,'positions')
    _close(out['equity'],eq,'decision equity')
    quotes = grid[(t-lo)//100]
    _require(np.all(np.isfinite(quotes)&(quotes>0)), 'unpriced decision')
    free = (pos==0)&~np.isin(t,exit_)
    orders = free & (calls!=0)
    _same(out['available'],free,'availability')
    _same(out['orders'],orders,'order mask')
    sub = np.flatnonzero(orders)
    potential = grid[(t[sub]-lo)//100+1]
    _same(sub[np.isfinite(potential)&(potential>0)],idx,'fill/cancel mismatch')
    due = np.isin(t+100,exit_[tr['reason']!='gap'])
    _same(out['pending'],np.where(orders,1,np.where(due,2,0)),'pending annotation')
    midpos,mid = marks(np.arange(lo,end+1,DAY,dtype=np.int64))
    _require(midpos[0]==midpos[-1]==0,'boundary inventory')
    mq = grid[::DAY//100]
    _same(out['midnight_quote'],np.r_[np.isfinite(mq)&(mq>0),False],'quote flags')
    _close(out['midnight'],mid,'midnight equity')
    _close(out['daily'],mid[1:]/mid[:-1]-1,'daily returns')
    _close(np.prod(1+out['daily']),cash,'daily compounding')

def verify_parent(key,t,b,p,grid,exact,out,spec,commit):
    """Check a diagonal against the externally authenticated 4A spec and commit.

    Build spec independently as in replay_stage4a.run_cell. Check all hashes
    against parent cell, upstream and archive before passing arrays here.
    """
    _require(key.inherited,'expected diagonal')
    lo,_,end = _bounds(key,None)
    expected = dict(fold=key.fold,seed=key.seed,policy=('X1|F|p20' if key.policy=='OP' else 'X3|F|p20'),
                    cutoff=.2,lo=lo,end=end,
                    design_sha256='4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37')
    for k,v in [('clock_sha256',t),('breakout_sha256',b)]:
        expected[k] = sha256(np.ascontiguousarray(v).tobytes()).hexdigest()
    required = {'forecast_sha256','grid_month_hashes','grid_source_identity'}
    _require(set(spec)==set(expected)|required and all(spec[k]==v for k,v in expected.items())
             and set(spec['grid_month_hashes'])=={f'{key.year}-{m:02}' for m in range(1,13)},
             '4A external binding')
    fp = sha256(json.dumps(spec,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    _require(commit['status']=='pass' and commit['pilot'] is False
             and commit['spec']==spec and commit['fingerprint']==fp,'4A parent commit')
    validate(key,t,b,p,grid,exact,out)

def compare_prefix(parent,out):
    """Compare the verified diagonal's prefix at the resolution saved by 4A."""
    n,d,m = len(out['calls']),len(out['daily']),len(out['trades'])
    _require(0<d<len(parent['daily']), 'not a partial account')
    for k in TRACE + ('trades','entry_price','exit_price','daily','midnight','midnight_quote'):
        # The exclusive end has no quote in the pilot. Its cash equity is valid.
        size = {'daily':d,'midnight':d+1,'midnight_quote':d,
                'trades':m,'entry_price':m,'exit_price':m}.get(k,n)
        q = out[k][:d] if k=='midnight_quote' else out[k]
        ref = parent[k][:size]
        if k in ('equity','daily','midnight'):
            _close(q,ref,'prefix '+k)
        else:
            _same(q,ref,'prefix '+k)
    _require(np.count_nonzero(parent['trades']['index']<n)==m,'prefix fill count')
    # Annual extrema cannot stand in for prefix extrema. validate() scans marks.

def compare_recovery(left,right):
    """Compare replay fields shared by in-memory and persisted accounts."""
    for k in FIELDS:
        _require(left[k].dtype==right[k].dtype,'recovery dtype '+k)
        _same(left[k],right[k],'recovery '+k)

def replay(key,t,b,p,grid,exact,account,*,pilot_days=None,parent=None):
    """Dispatch an authorized new account or one pilot prefix. No file writes.

    Pass the authenticated replay4a.account function, including its independent
    simulator cross-check. On unresolved_position_or_order extend the common
    pilot by a UTC day and rerun all prefixes. Never extend the annual guard.
    """
    lo,end,guard,pt,pb,pp = _inputs(key,t,b,p,grid,pilot_days)
    _require(key.inherited == (parent is not None) and
             (not key.inherited or pilot_days is not None), 'diagonal reuse or pilot')
    out = account(pt,pb,pp,np.ones(len(pt),bool),.20,'p20',lo,end,grid,exact,
                  'F',guard_end=guard)
    validate(key,t,b,p,grid,exact,out,pilot_days=pilot_days)
    if key.inherited:
        compare_prefix(parent,out)
    return out
