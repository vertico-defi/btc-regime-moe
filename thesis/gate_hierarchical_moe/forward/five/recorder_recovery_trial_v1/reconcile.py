"""Read-only independent source, accounting and forecast verification for completed fixtures."""
import argparse
from bisect import bisect_right
from collections import Counter
import copy
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import statistics
import sys
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parent))
import arm

def lines(path):
    if not path.exists():return []
    return [json.loads(line) for line in path.read_text().splitlines() if line]

def distribution(xs,scale=1):
    xs=sorted(v/scale for v in xs if v is not None)
    if not xs:return dict(n=0,median=None,p99=None,max=None)
    return dict(n=len(xs),median=statistics.median(xs),p99=xs[math.ceil(.99*len(xs))-1],max=xs[-1])

def unpack(blob):return json.loads(zlib.decompress(blob))

def same(a,b):
    def plain(v):
        if isinstance(v,dict):return {k:plain(x) for k,x in v.items()}
        return v.tolist() if hasattr(v,'tolist') else v
    def encode(v):return json.dumps(plain(v),sort_keys=True,allow_nan=False,separators=(',',':'))
    return encode(a)==encode(b)

def db_read(path):
    # The disposable workers must have closed their connections before analysis.
    if any(path.with_name(path.name+s).exists() for s in ('-wal','-journal')):
        raise RuntimeError('fixture still has an unresolved database transaction or reader')
    return sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)

def summarize(folder,models,count=None,pauses=None):
    count=arm.COUNT if count is None else count
    pauses=arm.STALL if pauses is None else pauses
    minutes=len(range(0,count,600))
    warm=arm.CFG["warmup_slots"]-1
    from account import Account
    from book import parse_book
    from features import Clock
    from cohort_journal import account_id
    name=folder.name
    outcome=json.loads((folder/'outcome.json').read_text())
    meta=json.loads((folder/'run.json').read_text())
    start,gen=meta['start'],meta['generation']
    assert meta['end']==start+100*count
    source=lines(folder/'source.jsonl');arrivals=lines(folder/'receipts.jsonl')
    times=[x[1] for x in arrivals]
    assert [i for i,_ in source]==list(range(len(source))) and [i for i,_ in arrivals]==list(range(len(arrivals)))
    assert times==sorted(times) and all(0<=i<len(source) and ns>=source[i][1] for i,ns in arrivals)
    assert all(sent>=(start+i*100-arm.CFG['source_lead_ms'])*arm.MS for i,sent in source)
    timings=lines(folder/'timings.jsonl')
    assert all(a[0]<b[0] for a,b in zip(timings,timings[1:]))
    timing={r[0]:r for r in timings}
    history=lines(folder/'health.jsonl')
    producer=lines(folder/'producer.jsonl')
    accepted=[r[0] for r in producer if r[2]]
    dropped=[r[0] for r in producer if not r[2]]
    stalls=lines(folder/'stalls.jsonl')
    db=db_read(folder/'fixture/tmp/synthetic'/name/'paper.sqlite3')
    assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
    decisions={t:unpack(b) for t,b in db.execute('select t,payload from decisions order by t')}
    ev={}
    for t,b in db.execute('select t,payload from events order by t,account,ordinal'):
        ev.setdefault(t,[]).append(unpack(b))
    raw=db.execute("select v from meta where k='checkpoint'").fetchone()
    cp=unpack(raw[0]) if raw else None
    clock=Clock(*models.reference.head[42][:2])
    models.hmm.t=models.hmm.q=None
    accounts={k:Account() for k in arm.ROSTER}
    seqs=[]
    eligible=[];timely=[];admitted=[];reset=longest=valid=signals=entries=exits=abstain=risk_veto=0
    valid_streak=0
    valid_endpoints=set()
    reset_indices=[]
    caplate=[]; lag=[]; infer=[]; commit=[]; panel=[]
    last=None
    pure_rows={}
    query='select ticks.*,captures.seq,captures.at_ns,captures.digest from ticks left join captures using(t) order by t'
    for t,ex,rx,uid,bid,bs,ask,az,i,at,d in db.execute(query):
        seqs.append(i)
        assert i==(t-start)//100 and t==start+i*100 and t*arm.MS<=at<(t+100)*arm.MS
        # The authoritative arrival log is evaluated with original UTC, independent of consumer time.
        qi=bisect_right(times,t*arm.MS)-1
        q=None
        if qi>=0:
            when=times[qi];exchange=source[qi][1]//arm.MS
            if t-exchange<=2000:
                q=parse_book(arm.message(qi,exchange),(when+arm.MS-1)//arm.MS)
        dbquote=None if uid is None else dict(bid=bid,bid_size=bs,ask=ask,ask_size=az,
                  mid=str((Decimal(bid)+Decimal(ask))/2),id=int(uid),exchange_ms=ex,receive_ms=rx)
        assert q==dbquote,(name,'receipt/quote mismatch',i)
        assert d==hashlib.sha256(json.dumps((gen,i,t,at,q),separators=(',',':'),sort_keys=True).encode()).hexdigest()
        row=timing[i]
        _,cap,began,model_ns,commit_ns,panel_ns,execution,finish,risk,finish_ns,commit_utc=row
        assert cap==at and began>=cap and len(execution)==5 and min(execution)>=began
        assert (commit_ns is None)==(commit_utc is None)
        if commit_utc is not None:assert commit_utc>=max(execution)
        if finish_ns is not None:assert began<=finish_ns<=min(execution) and finish_ns//arm.MS==finish
        prev=clock.streak
        features=clock.tick(t,q)
        if prev and (last!=t-100 or q is None):
            reset+=1
            reset_indices.append(i)
        valid_streak=(valid_streak+1 if last==t-100 else 1) if q else 0
        if q and i%600==0:valid_endpoints.add(i)
        last=t
        longest=max(longest,valid_streak)
        valid+=int(q is not None)
        assert (features is not None)==(t in decisions)
        action=decisions.get(t)
        if action:
            forecast=models.infer(features)
            assert all(same(forecast[k],action[k]) for k in ('predictions','state','state_reset','heads','economic_heads'))
            assert same(features,action['features'])
            assert finish==action['finished_ms'] and risk==action['risk_allowed'] and t<=finish
            timely_now=finish<t+100
            assert action['on_time']==(risk and timely_now)
            eligible.append(i)
            if timely_now:timely.append(i)
            if risk:admitted.append(i)
            risk_veto+=int(not risk)
            abstain+=sum(v['call']==0 for v in action['predictions'].values())
            pure_rows[i]=(action,features)
        expected=[]
        for j,k in enumerate(arm.ROSTER):
            acc=accounts[k];before=acc.position
            current=t*arm.MS<=execution[j]<(t+100)*arm.MS
            mid=q['mid'] if current and q is not None else None
            call=action['predictions'][k]['call'] if current and action and action['on_time'] and risk else None
            if action:
                intended=action['predictions'][k]['call'] if not (acc.halted or acc.position or acc.pending_side or acc.pending_reason or acc.gap_ms is not None) else 0
                assert action['prepared_entry_intents']['five'][k]==intended
            extra=[]
            if current and not risk and acc.pending_side:acc._missing(t,extra)
            for e in extra+acc.step(t,mid,call):
                if e['event']=='entry':assert current and risk and q and not before
                expected.append(dict(**e,cohort='five',policy=k,account=account_id('five',k)))
        assert sorted(expected,key=lambda x:x['account'])==ev.get(t,[]),(name,'economic event mismatch',i)
        signals+=sum(x['event']=='signal' for x in expected)
        entries+=sum(x['event']=='entry' for x in expected)
        exits+=sum(x['event']=='exit' for x in expected)
        caplate.append(cap-t*arm.MS);lag.append(began-cap)
        infer.append(model_ns);commit.append(commit_ns);panel.append(panel_ns)
    assert set(decisions)=={start+i*100 for i in eligible} and not set(ev).difference(start+i*100 for i in seqs)
    assert len(seqs)==len(set(seqs))==db.execute('select count(*) from captures').fetchone()[0]
    if cp:
        assert cp['cohort_index']=={'five':{'roster':list(arm.ROSTER),'t0':start}}
        assert cp['decisions']==len(eligible) and not cp['faulted'] and cp['pending_cohorts']=={}
        assert cp['missed']==(seqs[-1]-seqs[0]+1-valid)
        assert cp['timestamp_ms']==last and all(accounts[k].to_dict()==cp['accounts'][account_id('five',k)] for k in accounts)
    if outcome['status']=='complete':
        assert len(source)==count and len(timings)==len(seqs)
        assert db.execute('select clean,final_checkpoint from sessions order by rowid desc limit 1').fetchone()==(1,last)
        assert len(producer)==len(set(r[0] for r in producer))
        final_ack=json.loads((folder/'final-ack.json').read_text())
        assert final_ack['seq']==seqs[-1] and final_ack['seen_ns']>=timing[seqs[-1]][2]
        if name=='D':
            assert seqs==accepted
            committed={r[0]:r[10] for r in timings if r[10] is not None}
            last_ack=-1
            for i,cap,ok,depth,ack,seen in producer:
                assert last_ack<=ack and 0<=depth<=arm.CFG['fifo_slots']
                assert ack==-1 or (ack in committed and committed[ack]<=seen and ack<=i)
                last_ack=ack
    db.close()
    maxseq=seqs[-1] if seqs else -1
    observed=count if outcome['status']=='complete' else maxseq+1
    omissions=observed-len(seqs)
    endpoints=set(range(0,observed,600))
    captured_endpoints=endpoints.intersection(seqs)
    info=dict(status=outcome['status'],source_arrivals=len(arrivals),source_emitted=len(source),
              source_unreceived=len(source)-len(arrivals),valid_slots=valid,null_slots=len(seqs)-valid,
              observed_prefix_slots=observed,committed_slots=len(seqs),slot_omissions=omissions,
              out_of_interval_unobserved=count-observed,longest_valid_streak=longest,warmup_resets=reset,
              missing_minute_endpoints=len(endpoints-valid_endpoints),
              absent_minute_endpoints=len(endpoints-captured_endpoints),null_minute_endpoints=len(captured_endpoints-valid_endpoints),
              late_batches=len(eligible)-len(timely),
              eligible=len(eligible),timely=len(timely),risk_permitted=len(admitted),
              risk_and_timely=len(set(admitted)&set(timely)),risk_vetoed=risk_veto,abstaining_policy_calls=abstain,
              nonzero_intents=sum(sum(v!=0 for v in a['prepared_entry_intents']['five'].values()) for a in decisions.values()),
              signals=signals,entries=entries,exits=exits,open_positions_at_cutoff=sum(a.position!=0 for a in accounts.values()),
              pending_entries_at_cutoff=sum(bool(a.pending_side) for a in accounts.values()),
              overflow=len(dropped),capture_misses=(observed-len([r for r in producer if r[0]<observed])) if name=='D' else omissions,
              fifo_producer_observed_highwater=max((r[3] for r in producer),default=0),
              max_dequeue_age_since_capture_ms=max(lag,default=0)/arm.MS,
              max_process_age_since_slot_ms=max((r[2]-(start+r[0]*100)*arm.MS for r in timings),default=0)/arm.MS,
              pressure_stop=[h['alerts'] for h in history if h['alerts']],
              utc_start_ms=start,stalls=[],timing_ms={},memory_cpu={},bytes_end=sum(p.stat().st_size for p in folder.rglob('*') if p.is_file()))
    if name=='D':
        # Exact kernel-queue size immediately after put can race the consumer.
        # Each actual queue residency lies inside [end-of-capture, start-of-processing].
        # If both bounds coincide, the high-water mark is identified exactly.
        bound=water=0
        for _,delta in sorted([(r[1],1) for r in timings]+[(r[2],-1) for r in timings],key=lambda z:(z[0],-z[1])):
            water+=delta
            bound=max(water,bound)
        info['fifo_highwater_upper_bound']=min(arm.CFG['fifo_slots'],bound) if outcome['status']=='complete' else arm.CFG['fifo_slots']
    info['journal_final_bytes']=(folder/'fixture/tmp/synthetic'/name/'paper.sqlite3').stat().st_size
    info['scheduled_minutes_full']=minutes
    info['scheduled_minutes_post_warmup']=len(range(warm,count,600))
    info['timely_post_warmup']=sum(i>=warm for i in timely)
    info['eligible_post_warmup']=sum(i>=warm for i in eligible)
    info['recorded_minute_endpoints']=sum(i%600==0 for i in seqs)
    for label,series in [('slot_lateness',caplate),('consumer_lag',lag),('model_inference',infer),('checkpoint_commit',commit),('panel',panel)]:
        info['timing_ms'][label]=distribution(series,arm.MS)
    info['timing_ms']['origin_to_forecast_finish']=distribution([a['finished_ms']-t for t,a in decisions.items()])
    for role in ('source','recorder'):
        path=folder/(role+'_usage.json')
        if path.exists():info['memory_cpu'][role]=json.loads(path.read_text())
    info['memory_cpu']['consumer']=outcome['usage']
    if history:
        info['monitor']={
            'samples':len(history),'alerts':sum(bool(h['alerts']) for h in history),
            'min_available_kib':min(h['mem_kib'] for h in history),
            'min_free_bytes':min(h['free'] for h in history),
            'max_memory_psi_avg10':[max(h['memory_psi'][j] for h in history) for j in (0,1)],
            'max_io_psi_avg10':[max(h['io_psi'][j] for h in history) for j in (0,1)],
            'swap_page_delta':[history[-1]['swap'][j]-history[0]['swap'][j] for j in (0,1)],
            'production_missed_delta':history[-1]['production_missed']-history[0]['production_missed'],
            'max_heartbeat_age_ms':max(h['utc_ms']-h['production_slot'] for h in history)}
    ss=set(seqs)
    absent=set(range(observed))-ss
    injected=set()
    for i,begin,end,mono in stalls:
        if name=='A':
            injected.update(j for j in absent if begin<=(start+j*100)*arm.MS and (start+(j+1)*100)*arm.MS<=end)
    info['omission_causes']={'fifo_full':sum(j in absent for j in dropped),
                             'slot_entirely_inside_control_pause':len(injected),
                             'other_capture_or_scheduler':len(absent-injected-set(dropped)),
                             'present_but_no_valid_quote':len(seqs)-valid}
    info['late_execution_slots']=sum(any(v>=(start+r[0]*100+100)*arm.MS for v in r[6]) for r in timings)
    info['late_origin_signals']=sum(x['event']=='signal' for t,events in ev.items() if t in decisions and not decisions[t]['on_time'] for x in events)
    assert info['late_origin_signals']==0
    info['unique_accepted_sequences']=len(ss)
    info['checkpoint_reconciled']=bool(cp)
    info['clean_close']=outcome['status']=='complete'
    info['uncommitted_timing_rows']=len(timings)-len(seqs)
    info['hmm_resets']=sum(a['state_reset'] for a in decisions.values())
    info['utc_stop_ms']=outcome['utc_ms']
    for i,b,e,mono in stalls:
        after=next((v for v in seqs if v>i),None)
        nearby=[j for j in eligible if i<=j<=i+3]
        info['stalls'].append(dict(after_seq=i,start_offset_ms=(b-start*arm.MS)/arm.MS,
            requested_ms=pauses[i],monotonic_ms=mono/arm.MS,actual_pause_ms=(e-b)/arm.MS,next_committed_seq=after,
            omitted_next_three=sum(j not in ss for j in range(i+1,i+4)),
            nearby_forecast=[dict(seq=j,finish_ms=pure_rows[j][0]['finished_ms']-(start+j*100),timely=j in timely) for j in nearby]))
    info['missing_injections']=sorted(set(pauses)-{v[0] for v in stalls})
    assert len(stalls)==len(set(s[0] for s in stalls))
    assert all(m>=pauses[i]*arm.MS for i,b,e,m in stalls)
    info['reset_indices']=reset_indices
    info['cancel_entries']=sum(e['event']=='cancel_entry' for events in ev.values() for e in events)
    info['gap_exits']=sum(e['event']=='exit' and e.get('reason')=='gap' for events in ev.values() for e in events)
    info['risk_eligible_minutes']=len(admitted)
    info['initial_warmup_minutes']=minutes-info['scheduled_minutes_post_warmup']
    info['peak_disposable_bytes']=max((h.get('owned_bytes',0) for h in history),default=0)
    return info,pure_rows

def paired(a,b,models):
    common=sorted(set(a)&set(b))
    equal_input=equal_natural_state=equal_conditional=0
    raw={k:0 for k in arm.ROSTER};calls=raw.copy()
    maxreg=maxq=0
    def effective_priors(rows):
        priors={}
        for i in rows:
            prior=rows.get(i-600)
            import numpy as np
            priors[i]=models.hmm.pi if prior is None else np.asarray(prior[0]['state'])@models.hmm.transition
        return priors
    priors_a,priors_b=effective_priors(a),effective_priors(b)
    def group():
        return dict(n=0,state_exact=0,predictions_exact=0,calls_exact=0,max_state_abs=None,max_REG_abs=None)
    groups={key:group() for key in ('all','equal_effective_prior','different_effective_prior')}
    prev_by_seq={};prior=None
    for i,(act,f) in sorted(a.items()):
        prev_by_seq[i]=prior
        prior=(i,act['state'])
    for i in common:
        aa,fa=a[i];bb,fb=b[i]
        qdiff=max(abs(x-y) for x,y in zip(aa['state'],bb['state']))
        pdiff=abs(aa['predictions']['REG']['direction']-bb['predictions']['REG']['direction'])
        state_exact=same(aa['state'],bb['state'])
        group_key='equal_effective_prior' if same(priors_a[i],priors_b[i]) else 'different_effective_prior'
        for g in (groups['all'],groups[group_key]):
            g['n']+=1
            g['state_exact']+=state_exact
            g['predictions_exact']+=same(aa['predictions'],bb['predictions'])
            g['calls_exact']+=all(aa['predictions'][k]['call']==bb['predictions'][k]['call'] for k in arm.ROSTER)
            g['max_state_abs']=max(g['max_state_abs'] or 0,qdiff)
            g['max_REG_abs']=max(g['max_REG_abs'] or 0,pdiff)
        ax=dict(fa);bx=dict(fb)
        ax.pop('timestamp_ms');bx.pop('timestamp_ms')
        if not same(ax,bx):continue
        assert all(same(aa['predictions'][k],bb['predictions'][k]) for k in arm.ROSTER if k!='REG')
        if group_key=='equal_effective_prior':
            assert state_exact and same(aa['predictions'],bb['predictions'])
        equal_input+=1
        if state_exact:equal_natural_state+=1
        maxq=max(maxq,qdiff)
        maxreg=max(maxreg,pdiff)
        for k in raw:
            raw[k]+=same(aa['predictions'][k],bb['predictions'][k])
            calls[k]+=aa['predictions'][k]['call']==bb['predictions'][k]['call']
        prior=prev_by_seq[i]
        import numpy as np
        models.hmm.q=None if prior is None else np.array(prior[1])
        models.hmm.t=None if prior is None else fb['timestamp_ms']-(i-prior[0])*100
        x=models.infer(fb)
        assert same(x['predictions'],aa['predictions']) and same(x['state'],aa['state'])
        equal_conditional+=1
    return dict(natural_all_common_by_prior=groups,common_origins=len(common),same_input=equal_input,equal_prior_full_exact=equal_conditional,
                natural_state_exact=equal_natural_state,natural_predictions_exact=raw,natural_calls_exact=calls,
                max_state_abs=maxq if equal_input else None,max_REG_abs=maxreg if equal_input else None)

if __name__=='__main__':
    project,folder=map(lambda x:Path(x).resolve(),sys.argv[1:3])
    models=arm.bind(project).load()
    result={};batches={}
    for name in sys.argv[3:]:
        result[name],batches[name]=summarize(folder/'private'/name,models)
    if set(batches)=={'A','D'}:
        result['paired']=paired(batches['A'],batches['D'],models)
    print(json.dumps(result,indent=2,allow_nan=False))
