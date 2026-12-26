"""Pure aggregate trade and signal matching on verified account arrays.

Call only on accounts with independently verified clocks and state. No file or
network access; raw individual records stay with the caller in private storage.
Comparisons use timestamp and side, keep simultaneous opposites separate, and
classify every unmatched fill against the other path's contemporaneous state.
The output is descriptive and is not an additive Sharpe decomposition.
"""
import numpy as np

TRACE=('available','calls','orders','position','pending','scheduled')

def _check(t,a):
    if not isinstance(t,np.ndarray) or t.dtype!=np.int64 or t.ndim!=1 or not len(t) or np.any(np.diff(t)<=0):
        raise ValueError('invalid common timestamp clock')
    for key in TRACE:
        if key not in a or np.asarray(a[key]).shape!=t.shape:
            raise ValueError('account trace shape '+key)
    calls=np.asarray(a['calls']);pos=np.asarray(a['position']);orders=np.asarray(a['orders'])
    available=np.asarray(a['available']);scheduled=np.asarray(a['scheduled'])
    if not np.isin(calls,[-1,0,1]).all() or not np.isin(pos,[-1,0,1]).all():
        raise ValueError('invalid call or position')
    if orders.dtype!=np.bool_ or available.dtype!=np.bool_ or scheduled.dtype!=np.bool_:
        raise ValueError('invalid boolean state')
    if np.any(orders & (~available | (calls==0) | ~scheduled)):
        raise ValueError('inconsistent order state')
    tr=a['trades'];required={'index','entry','exit','side','reason','ret'}
    if tr.ndim!=1 or not required.issubset(tr.dtype.names or ()):
        raise ValueError('trade schema')
    ix=tr['index'];entry=tr['entry'];side=tr['side']
    if (np.any(ix<0) or np.any(ix>=len(t)) or (len(ix)>1 and np.any(np.diff(ix)<=0))
        or len(set(map(int,entry)))!=len(entry) or not np.isin(side,[-1,1]).all()
        or np.any(entry!=t[ix]+100) or np.any(calls[ix]!=side) or np.any(~orders[ix])
        or not np.isfinite(tr['ret']).all() or np.any(tr['ret']<=-1)):
        raise ValueError('trade and trace mismatch')
    return tr

def summarize(t,a):
    tr=_check(t,a);calls=a['calls'];orders=a['orders'];reasons=tr['reason'];count=len(tr)
    # This is additive in log wealth, not a decomposition of Sharpe.
    contribution={str(reason):float(np.log1p(tr['ret'][reasons==reason]).sum()) for reason in ('hit','timeout','gap')}
    return {'decision_count':len(t),'eligible_count':int(np.count_nonzero(a['scheduled'])),
            'long_calls':int(np.count_nonzero(calls==1)),
            'short_calls':int(np.count_nonzero(calls==-1)),
            'neutral_calls':int(np.count_nonzero(calls==0)),
            'submitted':int(np.count_nonzero(orders)),'fills':count,
            'cancelled':int(np.count_nonzero(orders)-count),
            'blocked_nonzero_calls':int(np.count_nonzero((calls!=0)&~a['available'])),
            'long_position_observations':int(np.count_nonzero(a['position']==1)),
            'short_position_observations':int(np.count_nonzero(a['position']==-1)),
            'flat_position_observations':int(np.count_nonzero(a['position']==0)),
            'exit_counts':{str(reason):int(np.count_nonzero(reasons==reason)) for reason in ('hit','timeout','gap')},
            'exit_log_wealth':contribution,
            'holding_ms_sum':int(np.sum(tr['exit']-tr['entry'])) if count else 0}

def compare(t,left,right):
    L=_check(t,left);R=_check(t,right)
    lm={int(row['entry']):row for row in L};rm={int(row['entry']):row for row in R}
    both=set(lm)&set(rm)
    common={ts for ts in both if int(lm[ts]['side'])==int(rm[ts]['side'])}
    opposite=both-common
    left_only=set(lm)-set(rm);right_only=set(rm)-set(lm)
    def classified(times, source, other, source_map, other_trades):
        fills=set(map(int,other_trades['index']))
        groups={'other_occupied':0,'other_pending':0,'other_unavailable':0,
                'other_cancelled':0,'other_abstained':0}
        for ts in times:
            i=int(source_map[ts]['index'])
            if other['position'][i]!=0: label='other_occupied'
            elif not other['available'][i] and other['pending'][i]!=0: label='other_pending'
            elif not other['available'][i]: label='other_unavailable'
            elif other['orders'][i] and i not in fills: label='other_cancelled'
            elif other['calls'][i]==0: label='other_abstained'
            else: raise ValueError('unmatched fill cannot be explained by other state')
            groups[label]+=1
        return groups
    lc,rc=left['calls'],right['calls']
    signals={'both_zero':int(np.count_nonzero((lc==0)&(rc==0))),
             'same_nonzero':int(np.count_nonzero((lc==rc)&(lc!=0))),
             'left_only':int(np.count_nonzero((lc!=0)&(rc==0))),
             'right_only':int(np.count_nonzero((lc==0)&(rc!=0))),
             'opposite':int(np.count_nonzero((lc!=0)&(rc!=0)&(lc!=rc)))}
    result={'left_entries':len(L),'right_entries':len(R),'common_same':len(common),'opposite':len(opposite),
            'left_fills':len(L),'right_fills':len(R),'common_same_side':len(common),
            'simultaneous_opposite':len(opposite),'left_only':len(left_only),'right_only':len(right_only),
            'fill_union':len(common)+len(opposite)+len(left_only)+len(right_only),
            'left_only_other_state':classified(left_only,left,right,lm,R),
            'right_only_other_state':classified(right_only,right,left,rm,L),
            'assumed_flat_calls':signals}
    def same_call_occupied(times,source_map,source,other):
        return sum(1 for ts in times if other['position'][int(source_map[ts]['index'])]!=0 and source['calls'][int(source_map[ts]['index'])]==other['calls'][int(source_map[ts]['index'])])
    result['left_only_same_call_other_occupied']=same_call_occupied(left_only,lm,left,right)
    result['right_only_same_call_other_occupied']=same_call_occupied(right_only,rm,right,left)
    if (result['left_fills']!=len(common)+len(opposite)+len(left_only)
        or result['right_fills']!=len(common)+len(opposite)+len(right_only)
        or sum(signals.values())!=len(t)):
        raise ValueError('matching totals do not reconcile')
    return result
