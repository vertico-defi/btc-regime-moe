"""Deterministic fine-grid midpoint simulator. Timestamps are integer 100ms slots."""
import numpy as np
import bisect

def crossed(price, anchor):
    """Return None when float64 cache cannot resolve a threshold comparison."""
    upper=anchor*1.005; lower=anchor*.995
    tolerance=8*np.finfo(float).eps*max(abs(price),abs(anchor))
    if abs(price-upper)<=tolerance or abs(price-lower)<=tolerance:return None
    return price>upper or price<lower

def replay(prices, decisions, hit_cutoff, *, start_slot=0, end_boundary_price=None, decimal_direction=None, grid_origin_ms=1625097600000, guard_end_slot=None):
    # The pilot uses the real annual guard even when the observed prefix ends earlier.
    if guard_end_slot is None: guard_end_slot=start_slot+len(prices)
    p=np.asarray(prices,dtype=float); instructions={int(k):(float(v[0]),float(v[1])) for k,v in decisions.items()}; equity=1.;qty=0.;last=None;peak=1.;minimum=1.;drawdown=0.;state=0;pending=None;expiry=None;anchor=None;gap=False;trades=[];events=[];daily={};entry=None;entry_equity=None;gap_start=None;occupancy={-1:0,0:0,1:0};missing_day=set();last_day=None
    decision_slots=sorted(instructions); i=0; boundary_equity={}; boundary_valid={}
    while i<len(p):
        slot=start_slot+i;price=p[i]; valid=np.isfinite(price) and price>0
        day=slot//864000
        if last_day is not None and day!=last_day and last_day not in daily: daily[last_day]=equity
        last_day=day;occupancy[state]+=1
        if slot%864000==0 and not valid: missing_day.add(day)
        if not valid:
            if state and not gap:gap=True;gap_start=slot
            if pending and pending[0]=='entry' and slot==pending[1]:events.append((slot,'cancel_entry'));pending=None
            if slot%864000==0:boundary_equity[day]=equity;boundary_valid[day]=False
            i+=1
            continue
        if last is not None:equity+=qty*(price-last)
        if slot%864000==0:boundary_equity[day]=equity;boundary_valid[day]=True
        last=price;peak=max(peak,equity);minimum=min(minimum,equity);drawdown=max(drawdown,1-equity/peak)
        if equity<=0: return {'complete':False,'reason':'nonpositive_equity','equity':equity,'events':events,'trades':trades}
        closed=False
        if state and gap:
            trades.append({'entry_slot':entry,'exit_slot':slot,'side':state,'entry_price':anchor,'exit_price':price,'reason':'gap','return':state*(price/anchor-1),'pnl':qty*(price-anchor),'unmarked_slots':slot-gap_start,'entry_equity':entry_equity});events.append((slot,'gap_close'));qty=0.;state=0;pending=None;gap=False;closed=True
        if pending and slot>=pending[1]:
            kind,_,side,reason=pending;pending=None
            if kind=='entry':
                state=side;qty=side*equity/price;anchor=price;entry=slot;entry_equity=equity;expiry=slot+6000;events.append((slot,'entry',side,price))
            else:
                trades.append({'entry_slot':entry,'exit_slot':slot,'side':state,'entry_price':anchor,'exit_price':price,'reason':reason,'return':state*(price/anchor-1),'pnl':qty*(price-anchor),'unmarked_slots':0,'entry_equity':entry_equity});events.append((slot,'exit',state,price,reason));state=0;qty=0.;closed=True
        if state and pending is None and slot>entry:
            crossing=crossed(price,anchor)
            if crossing is None:
                if decimal_direction is None:return {'complete':False,'reason':'ambiguous_float64_barrier_requires_source_decimal','slot':slot,'equity':equity,'events':events,'trades':trades}
                try:
                    exact=decimal_direction(grid_origin_ms+entry*100,grid_origin_ms+slot*100)
                    if exact not in (-1,0,1):raise ValueError('invalid exact barrier result')
                    crossing=exact!=0
                except Exception as exc:return {'complete':False,'reason':'source_decimal_lookup_failed','slot':slot,'error':str(exc),'equity':equity,'events':events,'trades':trades}
            reason='hit' if crossing else ('timeout' if slot>=expiry else None)
            if reason:pending=('exit',slot+1,0,reason)
        if not state and pending is None and not closed and slot in instructions and slot+6002<guard_end_slot:
            b,d=instructions[slot];side=1 if b>=hit_cutoff and d>=.55 else (-1 if b>=hit_cutoff and d<=.45 else 0)
            if side:pending=('entry',slot+1,side,None)
        daily[slot//864000]=equity
        if state==0 and pending is None:
            next_day=(day+1)*864000
            pos=bisect.bisect_right(decision_slots,slot)
            next_decision=decision_slots[pos] if pos<len(decision_slots) else start_slot+len(p)
            jump=max(1,min(next_day,next_decision,start_slot+len(p))-slot)
            occupancy[0]+=jump-1
            i+=jump
        else:i+=1
    end_slot=start_slot+len(p)
    if end_slot%864000==0:
        eprice=float(end_boundary_price) if end_boundary_price is not None else float('nan')
        ok=np.isfinite(eprice) and eprice>0
        end_equity=equity+qty*(eprice-last) if ok and last is not None else equity
        boundary_equity[end_slot//864000]=end_equity;boundary_valid[end_slot//864000]=bool(ok)
        if not ok:missing_day.add(end_slot//864000)
    complete=not state and not pending
    if last_day is not None and last_day not in daily:daily[last_day]=equity
    ledger_equity=1.+sum(t['pnl'] for t in trades)
    if complete and not np.isclose(equity,ledger_equity,rtol=1e-10,atol=1e-10):raise ArithmeticError('equity and trade ledger disagree')
    bdays=sorted(boundary_equity); returns=np.array([boundary_equity[b]/boundary_equity[a]-1 for a,b in zip(bdays,bdays[1:]) if b==a+1 and boundary_valid[a] and boundary_valid[b]]);sharpe=float(np.sqrt(365)*returns.mean()/returns.std(ddof=1)) if len(returns)>1 and returns.std(ddof=1)>0 and all(boundary_valid.values()) else None
    return {'complete':complete,'reason':None if complete else 'unresolved_position_or_order','equity':equity,'gross_compounded':equity-1,'sharpe':sharpe,'maximum_drawdown':drawdown,'minimum_equity':minimum,'maximum_equity':peak,'turnover':sum(2 for _ in trades)+(1 if state else 0),'events':events,'trades':trades,'daily_equity':daily,'missing_day_boundary_marks':sorted(missing_day),'occupancy_slots':occupancy,'ledger_equity':ledger_equity,'utc_boundary_equity':boundary_equity,'utc_boundary_valid':boundary_valid}
