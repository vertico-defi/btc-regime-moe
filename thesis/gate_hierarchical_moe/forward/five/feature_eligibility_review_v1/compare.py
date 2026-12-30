"""Chronological, read-only eligibility audit. Emits aggregates, never trades."""
import argparse
from collections import Counter
from contextlib import closing
from decimal import Decimal
import hashlib
from itertools import groupby
import json
import math
from pathlib import Path
import sqlite3
import statistics
import sys
import zlib

MIN = 60000
ROSTER = ("VOL", "NET", "FIX", "GATE", "REG")


def summary(times, eligible, resets, baseline):
    included = [t in eligible for t in times]
    runs = [sum(1 for _ in group) for valid, group in groupby(included) if not valid]
    return dict(scheduled=len(times), eligible=sum(included), additional=sum(t in eligible and t not in baseline for t in times),
                unavailable=len(times)-sum(included), availability_pct=round(100*sum(included)/len(times),4),
                observed_streak_breaks=sum(times[0]-MIN < t <= times[-1] for t in resets),
                unavailable_runs=len(runs), median_interruption_min=statistics.median(runs) if runs else 0,
                max_interruption_min=max(runs,default=0))


def endpoint_row(t, prices, pair, model):
    import numpy as np
    from features import original
    from features4a import price_features, book_features
    from signals6a import signals
    f = original(prices)
    mean,std = model.reference.head[42][:2]
    h = (np.array([f["log_v"],abs(f["T"]),abs(f["Z"])])-mean)/np.maximum(std,1e-8)
    x = np.r_[f["T"],f["Z"],f["J"],f["R"],h,f["I"],f["D"]]
    u = price_features(np.log(np.array(prices)))
    l = book_features(*pair)
    return dict(timestamp_ms=t, original=f, X0=x, price_extra=u, L1=l,
                signals=signals(x[None,:],u[None,:],l[None,:])[0], hmm_emission=np.array([f["log_v"],u[1]]))


def ordinary(v):
    if isinstance(v,dict):
        return {k:ordinary(x) for k,x in v.items()}
    return v.tolist() if hasattr(v,"tolist") else v


def identical(a,b):
    # Compare canonical serializations including all float digits and signed zeros.
    encode=lambda x: json.dumps(ordinary(x),sort_keys=True,allow_nan=False,separators=(",",":"))
    return encode(a)==encode(b)


def quality(record):
    t,ex,rx,uid,bid,bs,ask,az=record
    if ex is None or rx is None or not ex<=rx<=t or t-ex>2000 or uid is None:
        return False,False
    try:
        p,a=float(bid),float(ask)
        mid=0<p<a and math.isfinite(a)
        complete=mid and all(v is not None and 0<float(v)<float("inf") for v in (bs,az))
    except (ValueError,TypeError):
        return False,False
    return mid,complete


def observations(db, start, end, session_starts):
    endpoints,strict,breaks={},set(),[]
    prev=None
    streak=0
    session=None
    for row in db.execute("select t,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size from ticks "
                          "where t between ? and ? order by t",(start,end)):
        t=row[0]
        if t in session_starts:
            session=t
        mid,book=quality(row)
        if streak and (t!=prev+100 or not book):
            breaks.append(prev+100 if t!=prev+100 else t)
            streak=0
        if book:
            streak+=1
        if t%MIN==0:
            price=float((Decimal(row[4])+Decimal(row[6]))/2) if mid else None
            endpoints[t]=(price,row[4:8] if book else None,session)
            if streak>=18001:
                strict.add(t)
        prev=t
    return endpoints,strict,breaks


def clocks(times, endpoints, fence=False):
    mids,full,allbooks=set(),set(),set()
    flags={}
    for t in times:
        window=[endpoints.get(t-j*MIN,(None,None,None)) for j in range(31)]
        price=all(v[0] is not None for v in window)
        pair=all(v[1] is not None for v in window[:2])
        same=len({v[2] for v in window})==1
        if price and (same or not fence):
            mids.add(t)
            if pair:full.add(t)
            if all(v[1] is not None for v in window):allbooks.add(t)
        flags[t]=dict(current_mid_missing=window[0][0] is None,mid_window_missing=not price,
                      current_L1_missing=window[0][1] is None,previous_L1_missing=window[1][1] is None,
                      writer_boundary_only=price and not same)
    return mids,full,allbooks,flags


def endpoint_breaks(times, endpoints, field, fence=False):
    broken=[]
    previous=None
    for t in times:
        row=endpoints.get(t)
        valid=row is not None and row[field] is not None
        if previous is not None and (not valid or (fence and row[2]!=previous)):
            broken.append(t)
        previous=row[2] if valid else None
    return broken


def replay(db, times, endpoints, strict, full, model, minimal=None):
    import copy
    import numpy as np
    stored={t:json.loads(zlib.decompress(raw)) for t,raw in db.execute(
        'select t,payload from decisions where t between ? and ?',(times[0],times[-1]))}
    if set(stored)!=strict.intersection(times):
        raise ValueError(f"strict policy disagrees with {len(set(stored)^strict.intersection(times))} committed origins")
    model_a=copy.copy(model)
    model_a.hmm=copy.deepcopy(model.hmm)
    model_b=copy.copy(model)
    model_b.hmm=copy.deepcopy(model.hmm)
    results={}
    for t in times:
        if t not in full:continue
        row=endpoint_row(t,[endpoints[t-i*MIN][0] for i in range(30,-1,-1)],
                         [endpoints[t][1],endpoints[t-MIN][1]],model)
        b=model_b.infer(row)
        data=dict(alternative_reset=b["state_reset"])
        if minimal is not None:
            c_preds,c_q,c_reset=minimal[t]
            data['c_matches_b']={k:identical(c_preds[k],b['predictions'][k]) for k in ROSTER}
            data['c_q_equals_b']=identical(c_q,b['state'])
            data['c_reset']=c_reset
        if t in strict:
            fixed_prior=copy.copy(model)
            fixed_prior.hmm=copy.deepcopy(model_a.hmm)
            shared=fixed_prior.infer(row)
            a=model_a.infer(row)
            assert identical(shared['predictions'],a['predictions']) and identical(shared['state'],a['state'])
            saved=stored[t]
            for k in ("predictions","state","state_reset","heads","economic_heads"):
                if not identical(a[k],saved[k]):raise ValueError("strict replay mismatch: "+k)
            if not identical(row,saved['features']):raise ValueError("reconstructed feature mismatch")
            if minimal is not None:
                data['c_exact_a']={k:identical(c_preds[k],a['predictions'][k]) for k in ROSTER}
            data.update(exact={k:identical(a["predictions"][k],b["predictions"][k]) for k in ROSTER},
                        calls={k:a["predictions"][k]["call"]==b["predictions"][k]["call"] for k in ROSTER},
                        strict_reset=a["state_reset"],q_exact=identical(a["state"],b["state"]),
                        q_diff=float(np.max(np.abs(np.array(a['state'])-b['state']))),
                        reg_diff=abs(a["predictions"]["REG"]["direction"]-b["predictions"]["REG"]["direction"]),
                        ontime=saved["on_time"])
        results[t]=data
    return results


def minimal_replay(times, endpoints, mids, full, model):
    """C advances the filter on complete price emissions. Only REG consumes L1."""
    import copy
    import numpy as np
    from features import original
    from features4a import price_features
    from thin_path import call
    from regime import predict
    hmm=copy.deepcopy(model.hmm)
    results={}
    for t in times:
        if t not in mids:continue
        prices=[endpoints[t-i*MIN][0] for i in range(30,-1,-1)]
        f=original(prices)
        u=price_features(np.log(np.array(prices)))
        j=f['J']
        burst=j*np.tanh(u[4]) if u[4]>0 and j*u[0]>0 and abs(j)>=1 else 0.
        v=1./(1.+np.exp(-np.clip(burst/model.econ.scale[3],-3.,3.)*model.econ.gain[3]))
        b,_,_,ref=model.reference.predict(f,42)
        probabilities={'VOL':v, 'NET':ref['S']['p'], 'FIX':ref['F']['p'], 'GATE':ref['N']['p']}
        q,reset=hmm.update(t,[f['log_v'],u[1]])
        if t in full:
            row=endpoint_row(t,prices,[endpoints[t][1],endpoints[t-MIN][1]],model)
            pp,_=predict(row['signals'],model.fit['scale'],q,model.fit)
            probabilities['REG']=pp[2]
        preds={}
        for k,p in probabilities.items():
            cut=.2 if k in ('VOL','REG') else .15
            decision,reason=call(b,p,cut)
            pred=dict(breakout=b,threshold=cut,direction=float(p),joint=[b*p,b*(1-p),1-b],call=decision,reason=reason)
            if k in ('FIX','GATE'):
                r=ref['F' if k=='FIX' else 'N']
                pred.update(weights=r['weights'],experts=r['experts'])
            preds[k]=pred
        results[t]=(preds,q.tolist(),reset)
    return results


def describe(times, sets, breaks, flags, results):
    strict,mids,full,allbooks=sets
    policies=dict(A=strict,B=full,C_price=mids,C_REG=full,C_joint=full)
    counters={name:summary(times,mask,br,strict) for (name,mask),br in
              zip(policies.items(),(breaks[0],breaks[1],breaks[1],breaks[1],breaks[1]))}
    common=[results[t] for t in times if t in strict]
    compared=[results[t] for t in times if t in full]
    missing=Counter({k:0 for k in flags[times[0]]})
    for t in times:
        missing.update({k:int(v) for k,v in flags[t].items()})
    return dict(policies=counters,missing=dict(missing),complete_features_strictly_excluded=sum(t in full-strict for t in times),
                all_31_full_books=sum(t in allbooks for t in times),common=len(common),
                strict_equals_saved=len(common),timely_and_risk_allowed=sum(x['ontime'] for x in common),
                exact_alternative={k:sum(x['exact'][k] for x in common) for k in ROSTER},
                equal_calls={k:sum(x['calls'][k] for x in common) for k in ROSTER},
                q_exact=sum(x['q_exact'] for x in common),q_max_change=max((x['q_diff'] for x in common),default=None),
                reg_max_change=max((x['reg_diff'] for x in common),default=None),
                strict_filter_initializations=sum(x['strict_reset'] for x in common),
                alternative_filter_initializations=sum(x['alternative_reset'] for x in compared))


def main(args):
    path=args.snapshot.resolve()
    if path.stat().st_mode & 0o222 or any(path.with_name(path.name+s).exists() for s in ('-wal','-shm','-journal')):
        raise ValueError("use only an isolated, closed, read-only snapshot")
    with path.open('rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()==args.sha256
    sys.path.insert(0,str(args.experiments.resolve()/'gate_moe_forward_five/src'))
    from five_models import load
    model=load()
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
        head=json.loads(zlib.decompress(db.execute("select v from meta where k='checkpoint'").fetchone()[0]))
        lo=head['cohort_index']['five']['t0']
        hi=head['timestamp_ms']
        assert db.execute('select min(t) from decisions').fetchone()==(lo,)
        assert db.execute('select max(t) from ticks').fetchone()==(hi,)
        # Include the 30-minute real lookback supporting enrollment and identify its writer.
        start=db.execute('select max(first_slot) from sessions where first_slot<=?',(lo-30*MIN,)).fetchone()[0]
        sessions={t for t, in db.execute('select first_slot from sessions where first_slot is not null')}
        ep,strict,slot_breaks=observations(db,start,hi,sessions)
        times=list(range(lo,hi+1,MIN))
        mids,full,allbooks,flags=clocks(times,ep)
        fenced=clocks(times,ep,fence=True)[1]
        minimal=minimal_replay(times, ep, mids, full, model)
        assert strict.intersection(times)<=full
        scored=replay(db,times,ep,strict,full,model,minimal)
        fenced_scores=replay(db,times,ep,strict,fenced,model)
        fenced_breaks=endpoint_breaks(range((start+MIN-1)//MIN*MIN,hi+1,MIN),ep,0,fence=True)
        price_breaks=endpoint_breaks(range((start+MIN-1)//MIN*MIN,hi+1,MIN),ep,0)
        def report(a,b):
            selection=[t for t in times if a<=t<=b]
            r=describe(selection,(strict,mids,full,allbooks),(slot_breaks,price_breaks),flags,scored)
            r['missing_feature_groups']={
                '31_price_features_and_breakout':sum(t not in mids for t in selection),
                'current_book_channels':sum(flags[t]['current_L1_missing'] for t in selection),
                'one_minute_book_changes':sum(flags[t]['current_L1_missing'] or flags[t]['previous_L1_missing'] for t in selection),
                'REG_full_inputs':sum(t not in full for t in selection)}
            # Interval-specific reset counts; exclude events prior to its first scheduled origin.
            for k,v in r['policies'].items():
                v['observed_streak_breaks']=sum(a<=t<=b for t in (slot_breaks if k=='A' else price_breaks))
            common_bc=[scored[t] for t in selection if t in full]
            common_ac=[scored[t] for t in selection if t in strict]
            r['C_exact_B']={k:sum(v['c_matches_b'][k] for v in common_bc) for k in ROSTER}
            r['C_exact_A']={k:sum(v['c_exact_a'][k] for v in common_ac) for k in ROSTER}
            r['C_q_equals_B']=sum(v['c_q_equals_b'] for v in common_bc)
            r['C_filter_initializations']=sum(minimal[t][2] for t in selection if t in mids)
            alt=describe(selection,(strict,mids,fenced,allbooks),(slot_breaks,fenced_breaks),flags,fenced_scores)
            r['with_writer_fence']={k:alt[k] for k in ('exact_alternative','equal_calls','q_exact','q_max_change','reg_max_change','alternative_filter_initializations')}
            r['with_writer_fence']['policy']=alt['policies']['B']
            r['with_writer_fence']['policy']['observed_streak_breaks']=sum(a<=t<=b for t in fenced_breaks)
            return r
        out=dict(enrolled=report(lo,hi),focus=report(args.focus_start,args.focus_end),
                 all_endpoint_price_without_book=sum(v[0] is not None and v[1] is None for v in ep.values()),
                 last_committed=hi)
    print(json.dumps(out,indent=2,allow_nan=False))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("snapshot",type=Path)
    p.add_argument("sha256")
    p.add_argument("experiments",type=Path)
    p.add_argument("focus_start",type=int)
    p.add_argument("focus_end",type=int)
    main(p.parse_args())
