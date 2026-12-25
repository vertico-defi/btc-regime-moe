"""Bounded paper execution for the historical Phase 3D study.

The supervised price-path cache is never an account input. The account adapter
checks its own decisions and marks against an independent replay through the
authenticated upstream simulator on the *original* probabilities. Only the set
of approved instructions, never b or p, is filtered before that reference call.
"""
import hashlib
import json
import math
from pathlib import Path
import numpy as np

STOP = 1767225600000
DAY = 86400000
EPS8 = 8 * np.finfo(float).eps
TOL = 2e-10
TRADE = np.dtype([('index','i8'),('entry','i8'),('exit','i8'),('side','i1'),
                  ('reason','U7'),('ret','f8'),('gap_ms','i8')])


def _require(ok, msg):
    if not ok:
        raise ValueError('replay3d: ' + msg)


def _close(x, y, msg):
    _require(np.allclose(x, y, rtol=0., atol=TOL, equal_nan=False), msg)


def _valid(x):
    return math.isfinite(x) and x > 0


def _open(c, reader, lo, end):
    # Check bounds before opening or invoking a grid/decimal reader.
    _require(0 <= lo < end <= STOP and lo % 100 == end % 100 == 0
             and c.get('lo',lo) <= lo and end <= c.get('end',end), 'grid bounds')
    t = c['t']
    _require(t.dtype == np.int64 and t.ndim == 1 and np.all(t % 60000 == 0)
             and np.all(np.diff(t) > 0) and np.all((0 <= t) & (t < STOP)), 'clock')
    source = reader(int(lo),int(end)) if callable(reader) else reader
    _require(source.shape == ((end-lo)//100,) and source.dtype == np.float64, 'grid')
    return np.asarray(source)


def _resolve(exact, a, b):
    _require(exact is not None and 0 <= a < b < STOP, 'missing bounded exact resolver')
    v = exact(int(a),int(b))
    _require(v in (-1,0,1), 'invalid decimal direction')
    return int(v)


def _event(grid, i, lo, exact):
    """First event from a signed-neutral hypothetical order. No global future panel."""
    n = len(grid)
    entry = lo+100*i
    if i >= n:
        return -1,-1,np.nan,-1,'unsettled',-2,0
    a = float(grid[i])
    if not _valid(a):
        return -1,-1,0.,entry,'cancel',-2,0
    high, low = a*1.005, a*.995
    # A wider first pass catches every near-boundary case. Use the actual
    # historical tolerance only for the few possible first event indices.
    path = grid[i+1:i+6001]
    near = 2*EPS8*a
    candidates = (path >= high-near) | (path <= low+near) | ~np.isfinite(path)
    first, reason, j = 0,'timeout',i+6001
    if candidates.any():
        for offset in np.flatnonzero(candidates):
            k = i+1+int(offset)
            v = float(grid[k])
            if not _valid(v):
                first,j = -2,k
                break
            tol = EPS8*max(a,v)
            if abs(v-high) <= tol or abs(v-low) <= tol:
                side = _resolve(exact,entry,lo+100*k)
            else:
                side = int(v>high)-int(v<low)
            if side:
                first,reason,j = side,'hit',k+1
                break
    if j >= n:
        if first == 0 and i+6000 >= n:
            first = -2
        return entry,-1,np.nan,-1,'unsettled',first,0
    gap = 0
    if not _valid(float(grid[j])):
        # If a trigger was already observed, its hit label survives a gap on
        # the pending exit tick. Otherwise first=-2 (unknown/censored).
        start = j
        while j < n:
            block = grid[j:j+16384]
            valid = np.isfinite(block) & (block>0)
            if valid.any():
                j += int(valid.argmax())
                break
            j += len(block)
        gap = (j-start)*100
        if j == n:
            return entry,-1,np.nan,-1,'unsettled',first,gap
        reason = 'gap'
    at = lo+j*100
    return entry,at,float(grid[j])/a-1,at,reason,first,gap


def _slow(grid, t, lo, exact):
    """Independent literal slot machine for the sampled label audit."""
    at = int(t)+100
    stop = lo+100*len(grid)
    if at >= stop:
        return -1,-1,np.nan,-1,'unsettled',-2,0
    a = float(grid[(at-lo)//100])
    if a <= 0 or not math.isfinite(a):
        return -1,-1,0.,at,'cancel',-2,0
    missed, hit, pending = 0,-2,None
    for now in range(at+100,stop,100):
        v = float(grid[(now-lo)//100])
        if v <= 0 or not math.isfinite(v):
            missed += 100
            continue
        if missed or pending:
            return at,now,(v-a)/a,now,'gap' if missed else pending,hit,missed
        up,down = a*1.005,a*.995
        tol = 8*math.ulp(1.)*max(v,a)
        if min(abs(v-up),abs(v-down)) <= tol:
            direction = _resolve(exact,at,now)
        elif v > up:
            direction = 1
        elif v < down:
            direction = -1
        else:
            direction = 0
        if direction != 0:
            pending,hit = 'hit',direction
        elif now-at == 600000:
            pending,hit = 'timeout',0
    return at,-1,np.nan,-1,'unsettled',hit,missed


_FIELDS = ('entry_ms','exit_ms','ret_long','settled_ms','reason','first_hit','gap_ms')


def _needed(c, lo, end, need):
    t = c['t']
    m = np.asarray(need)
    _require(m.dtype==bool and m.shape==t.shape, 'candidate shape')
    ids = np.flatnonzero(m)
    _require(np.all(t[ids]>=lo) and np.all(t[ids]+600200<end), 'ungoverned candidate')
    return ids


def hypothetical(c,grid_reader,exact,lo,end,need,*,sample=256,progress=None):
    """One full-clock array per field. Skip rows have no defined payoff."""
    rows = _needed(c,lo,end,need)
    grid = _open(c,grid_reader,lo,end)
    t = c['t']
    result = dict(entry_ms=np.full_like(t,-1), exit_ms=np.full_like(t,-1),
                  ret_long=np.full(t.shape,np.nan), settled_ms=np.full_like(t,-1),
                  reason=np.full(t.shape,'skip',dtype='U9'), first_hit=np.full(len(t),-2,'i1'),
                  gap_ms=np.zeros_like(t), checked=np.zeros(len(t),bool))
    columns = [result[k] for k in _FIELDS]
    for j,k in enumerate(rows):
        if progress and j % 16384 == 0:
            progress(done=j,total=len(rows))
        i = (int(t[k])-lo)//100
        _require(_valid(grid[i]), 'invalid decision slot')
        outcome = _event(grid,i+1,lo,exact)
        for column,v in zip(columns,outcome):
            column[k] = v
    if sample:
        verify_sample(c,grid,exact,lo,end,need,result,sample=sample)
    return result


def verify_sample(c,grid_reader,exact,lo,end,need,h,sample=256):
    """Deterministic stratification includes both hit signs, gaps, boundaries and cancellations."""
    rows = _needed(c,lo,end,need)
    grid = _open(c,grid_reader,lo,end)
    chosen = set()
    if len(rows):
        chosen.update((int(rows[0]),int(rows[-1])))
    def add(mask):
        subset = rows[mask]
        if len(subset):
            chosen.update(int(i) for i in subset[np.linspace(0,len(subset)-1,min(4,len(subset)),dtype=int)])
    reason = h['reason'][rows]
    for key in ('cancel','gap','hit','timeout','unsettled'):
        add(reason==key)
    for first in (-2,-1,0,1):
        add(h['first_hit'][rows]==first)
    add((h['exit_ms'][rows]-h['entry_ms'][rows]==600100)&(reason=='hit'))
    add((reason=='gap')&(h['first_hit'][rows]!=-2))
    for arm in ('F','A','N'):
        p = c.get('ps',{}).get(arm)
        if p is not None:
            v = p[rows]
            side = (v>=.55).astype(int)-(v<=.45).astype(int)
            add(h['first_hit'][rows]*side==-1)
    rng = np.random.default_rng(20261219)
    for k in rng.permutation(rows):
        if len(chosen)>=sample:
            break
        chosen.add(int(k))
    for k in sorted(chosen):
        reference = _slow(grid,int(c['t'][k]),lo,exact)
        for key,value in zip(_FIELDS,reference):
            u = h[key][k]
            if key=='ret_long':
                ok = (math.isnan(u) and math.isnan(value)) or math.isclose(u,value,abs_tol=2e-14,rel_tol=0.)
            else:
                ok = u==value
            _require(ok,'slow reference '+key+' at row '+str(k))
        h['checked'][k] = True
    return len(chosen)


def _directions(c,calls):
    v = np.asarray(calls)
    _require(v.shape == c['t'].shape and v.dtype.kind=='i'
             and ((v>=-1)&(v<=1)).all(),'screened calls')
    return v.astype(np.int8,copy=False)


def scan(c,h,calls):
    """Count-only calibration replay. Read release timestamps only upon submission."""
    choices = np.flatnonzero(_directions(c,calls))
    times = c['t'][choices]
    release = h['settled_ms'][choices]
    enter = h['entry_ms'][choices]
    submitted,filled = [],[]
    busy = -1
    for j in range(len(choices)):
        if times[j] <= busy:
            continue
        busy = release[j]
        if busy < times[j]+100:
            raise RuntimeError('unresolved_position_or_order')
        submitted.append(choices[j])
        if enter[j] >= 0:
            filled.append(choices[j])
    return np.asarray(submitted,dtype='i8'), np.asarray(filled,dtype='i8')


def verify_orders(c,a,h):
    """Cross-check against isolated orders only after account output is sealed."""
    sub,filled = scan(c,h,a['calls'])
    tr = a['trades']
    _require(np.array_equal(sub,np.flatnonzero(a['orders'])) and
             np.array_equal(filled,tr['index']), 'hypothetical order parity')
    for key,field in [('entry','entry_ms'),('exit','exit_ms'),('reason','reason'),('gap_ms','gap_ms')]:
        _require(np.array_equal(tr[key],h[field][filled]), 'hypothetical '+key)
    _require(np.array_equal(tr['side'],a['calls'][filled]), 'order side')
    _close(tr['ret'],tr['side']*h['ret_long'][filled], 'submission returns')
    cancels = sub[h['entry_ms'][sub]<0]
    _require(np.all(h['reason'][cancels]=='cancel') and np.all(h['ret_long'][cancels]==0)
             and np.array_equal(h['settled_ms'][cancels], c['t'][cancels]+100), 'cancellations')
    _require(np.array_equal(tr['exit'],h['settled_ms'][filled]), 'settlement')
    return int(len(sub))


def _marks(grid,times,lo,trades,prices,cash):
    """Mark through time from closed-trade cash and current entry quantity."""
    done = np.searchsorted(trades['exit'],times,side='right')
    active = np.searchsorted(trades['entry'],times,side='right') > done
    pos = np.zeros(len(times),'i1')
    equity = cash[done]
    rows = done[active]
    pos[active] = trades['side'][rows]
    quotes = grid[(times[active]-lo)//100]
    _require(np.all(np.isfinite(quotes) & (quotes>0)), 'missing held mark')
    equity[active] *= 1 + pos[active]*(quotes/prices[rows]-1)
    return equity,pos


def _digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''):
            h.update(chunk)
    return h.hexdigest()


def _reference(r,out,events,prices,closes,lo,end,prefix=False):
    """Structured ledger, event order and fine-grid checks for replay or control."""
    _require(r['complete'] and not r['reason'],'unfinished reference')
    _require([tuple(e) for e in r['events'] if e[0]*100<end] == events, 'event order')
    ref = [x for x in r['trades'] if x['entry_slot']*100<end]
    tr = out['trades']
    _require(len(tr)==len(ref),'trade count')
    cash = 1.
    for j,k in enumerate(ref):
        _require(tr['entry'][j]==k['entry_slot']*100 and tr['exit'][j]==k['exit_slot']*100
                 and tr['side'][j]==k['side'] and tr['gap_ms'][j]==k['unmarked_slots']*100
                 and tr['reason'][j]==k['reason'] and k['entry_price']==prices[j]
                 and k['exit_price']==closes[j], 'ledger fields')
        _require(abs(tr['ret'][j]-k['return'])<=2e-14 and abs(cash-k['entry_equity'])<=TOL
                 and abs(k['pnl']-cash*tr['ret'][j])<=TOL, 'ledger economics')
        cash *= 1.+tr['ret'][j]
    src = {int(k):v for k,v in r['utc_boundary_equity'].items()}
    _close(out['midnight'],[src[d] for d in range(lo//DAY,end//DAY+1)],'midnight marks')
    _close(out['terminal'],cash,'terminal versus compounded ledger')
    if not prefix:
        _close(out['extrema'], [r['minimum_equity'],r['maximum_equity'],r['equity'],
                               r['maximum_drawdown'],r['turnover']], 'fine-grid metrics')


def _control(path,c,arm,sel,out,events,prices,closes,lo,end,guard_end):
    path = Path(path)
    cm = json.loads((path/'COMMIT.json').read_bytes())
    _require(cm['account_sha256']==_digest(path/'COMPLETE.json'),'reference account hash')
    r = json.loads((path/'COMPLETE.json').read_bytes())
    _require(r['trace_sha256']==_digest(path/'decision_trace.npz') and
             r['frozen_sha256']==cm['input_hash'] and not r['pilot'],'reference trace hash')
    _require((r['start'],r['end'],r['guard_end'])==(lo,guard_end,guard_end)
             and r['arm'].split('@')[0]==arm,'control identity')
    with np.load(path/'decision_trace.npz',allow_pickle=False) as trace:
        n = len(sel)
        _require(np.searchsorted(trace['timestamp'],end)==n,'reference calendar')
        for field,array in [('timestamp',c['t']),('B',c['B']),('direction',c['ps'][arm]),
                            ('group',c['group']),('position',out['position']),
                            ('scheduled',out['scheduled']),('flat_opportunity',out['available']),
                            ('order',out['orders']),('pending',out['pending'])]:
            _require(np.array_equal(trace[field][:n],array[sel]),'reference '+field)
        _close(out['equity'][sel],trace['equity'][:n],'reference equity')
    days = r['daily_returns'][:len(out['daily'])]
    _require([row['day'] for row in days]==list(range(lo//DAY,end//DAY)),'UTC day order')
    _close(out['daily'],[row['return'] for row in days],'reference daily')
    _reference(r,out,events,prices,closes,lo,end,prefix=end!=guard_end)


def account(c,grid_reader,exact,lo,end,calls,*,guard_end=None,control=None,progress=None,arm=None):
    """One bounded run. Pass arm='F', 'A' or 'N' for all production accounts.

    A prefix pilot keeps the true annual guard. Signals outside [lo,end) are
    ignored. Time expiry or outage across the prefix raises rather than closing.
    """
    if guard_end is None:
        guard_end = end
    _require(lo%DAY==end%DAY==0 and end<=guard_end<=STOP and
             guard_end<=c.get('end',guard_end),'UTC/account guard')
    grid = _open(c,grid_reader,lo,end)
    t = c['t']
    within = (lo<=t)&(t<end)
    sel = np.flatnonzero(within)
    scheduled = within & (t+600200<guard_end)
    calls = np.where(within,_directions(c,calls),np.int8(0))
    _require(not (calls[~scheduled]!=0).any(),'call outside calendar')
    decision_prices = grid[(t[sel]-lo)//100]
    _require(np.all(np.isfinite(decision_prices) & (decision_prices>0)), 'unpriced decision')
    if arm is not None:
        _require(arm in ('F','A','N'),'bad arm')
        p = c['ps'][arm]
        raw = (p>=.55).astype('i1')-(p<=.45).astype('i1')
        _require(np.all((calls==0)|(calls==raw)), 'call direction')
    else:
        _require(control is None and 'ps' not in c,'real accounts require an arm')
    orders = np.zeros(len(t),bool)
    high = low = cash = 1.
    dd = 0.
    records,prices,closes,history,events = [],[],[],[1.],[]
    last = -1
    # Visit approved decisions in order, lock the account through settlement.
    # This account does not read a stored hypothetical outcome or previous ledger.
    approved = np.flatnonzero(calls)
    for count,k in enumerate(approved):
        if progress and count%32768==0:
            progress(done=count,total=len(approved))
        at = int(t[k])
        if at<=last:
            continue
        orders[k] = True
        i = (at-lo)//100+1
        entry,exit_,r,settled,reason,hit,gap = _event(grid,i,lo,exact)
        if settled<0:
            raise RuntimeError('unresolved_position_or_order')
        last = settled
        if reason=='cancel':
            events.append((settled//100,'cancel_entry'))
            continue
        j = (exit_-lo)//100
        opening,closing = float(grid[i]),float(grid[j])
        side = int(calls[k])
        # Every valid mark including the actual exit, with gaps kept at risk.
        # A long outage has no intermediate valid marks; avoid materializing it.
        stop = j-gap//100 if gap else j+1
        path = grid[i:stop]
        if gap:
            path = np.append(path,closing)
        marks = cash+(side*cash/opening)*(path-opening)
        _require(np.isfinite(marks).all() and marks.min()>0,'insolvency or invalid price')
        peaks = np.maximum.accumulate(marks)
        np.maximum(peaks,high,out=peaks)
        dd = max(dd,float((1-marks/peaks).max()))
        high,low,cash = float(peaks[-1]),min(low,float(marks.min())),float(marks[-1])
        history.append(cash)
        prices.append(opening)
        closes.append(closing)
        records.append((k,entry,exit_,side,reason,side*r,gap))
        events.append((entry//100,'entry',side,opening))
        events.append((exit_//100,'gap_close') if gap else (exit_//100,'exit',side,closing,reason))
    tr = np.array(records,dtype=TRADE)
    history,prices,closes = np.asarray(history),np.asarray(prices),np.asarray(closes)
    days = np.arange(lo,end+1,DAY,dtype=np.int64)
    boundary,held = _marks(grid,days,lo,tr,prices,history)
    # The exclusive right boundary is valued as cash, without a quote lookup.
    _require(held[0]==held[-1]==0,'boundary inventory')
    midquoted = np.zeros(len(days),bool)
    mp = grid[(days[:-1]-lo)//100]
    midquoted[:-1] = np.isfinite(mp)&(mp>0)
    _require(not np.any((~midquoted)&(held!=0)),'unpriced held midnight')
    daily = boundary[1:]/boundary[:-1]-1
    _close(np.prod(1+daily),cash,'daily compounding')
    _close(np.log1p(tr['ret']).sum(),math.log(cash),'log compounding')
    equity,position = _marks(grid,t,lo,tr,prices,history)
    available = within & (position==0) & ~np.isin(t,tr['exit'])
    _require(np.array_equal(available & (calls!=0),orders),'independent availability')
    # Historical pending code is a reporting annotation, never a decision input.
    pend_exit = np.isin(t+100,tr['exit'][tr['reason']!='gap'])
    pending = np.where(orders,1,np.where(pend_exit,2,0)).astype('i1')
    out = dict(available=available,calls=calls,orders=orders,trades=tr,terminal=cash,
               daily=daily,extrema=np.array([low,high,cash,dd,2*len(tr)]),
               equity=equity,position=position,pending=pending,scheduled=scheduled,
               midnight=boundary,midnight_quote=midquoted,entry_price=prices,exit_price=closes)
    if arm is not None:
        # The authenticated upstream implementation iterates literal 100ms
        # ticks and sums inventory P&L incrementally, unlike the path above.
        from simulator import replay
        instructions = {int(t[i]//100):(float(c['B'][i]),float(p[i])) for i in approved}
        r = replay(grid,instructions,0.,start_slot=lo//100,end_boundary_price=None,
                   decimal_direction=exact,grid_origin_ms=0,guard_end_slot=guard_end//100)
        _reference(r,out,events,prices,closes,lo,end)
    if control is not None:
        _control(control,c,arm,sel,out,events,prices,closes,lo,end,guard_end)
    return out
