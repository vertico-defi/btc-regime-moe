"""Read-only prefix and full-interval review. Input, execution traces and ledgers remain private."""
from collections import Counter,deque
from contextlib import ExitStack,closing
from decimal import Decimal
from pathlib import Path
import csv,datetime as dt,fcntl,hashlib,heapq,json,math,sqlite3,sys,zlib

def utc(t):
    return dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).isoformat(timespec='milliseconds')

def ro(path):
    wal=path.with_name(path.name+'-wal')
    if wal.exists() and wal.stat().st_size:
        assert path.with_name(path.name+'-shm').is_file(), 'copy evidence privately before WAL recovery'
        options='mode=ro'
    else:
        assert not path.with_name(path.name+'-journal').exists()
        options='mode=ro&immutable=1'
    con=sqlite3.connect(path.resolve().as_uri()+'?'+options,uri=True,timeout=1)
    con.execute('pragma query_only=ON')
    con.execute('begin')
    return con

def unpack(raw):return json.loads(zlib.decompress(raw))
def lines(path):
    with path.open('rb') as f:
        for line in f:
            if not line.endswith(b'\n'):break
            yield json.loads(line)

def percentile(series):
    a=sorted(series)
    return dict(n=len(a),p50_ms=a[math.ceil(.5*len(a))-1] if a else None,p99_ms=a[math.ceil(.99*len(a))-1] if a else None,max_ms=a[-1] if a else None)

def ledger_book(row):
    ex,rx,uid,b,bs,a,az=row
    if uid is None:
        assert all(v is None for v in row)
        return None
    return dict(exchange_ms=ex,receive_ms=rx,id=int(uid),bid=b,bid_size=bs,ask=a,ask_size=az,mid=str((Decimal(b)+Decimal(a))/2))

def verify_fill_ledger(db,roster,checkpoint,account_id):
    """Recalculate all realized wealth, open quantities, and turnover from durable fills alone."""
    cash={k:10000.0 for k in roster}
    holding={k:None for k in roster}
    trades=Counter()
    for t,payload in db.execute('select t,payload from events order by t,account,ordinal'):
        e=unpack(payload);k=e['policy']
        assert e['account']==account_id('five',k) and e['t']==t and k in cash
        if e['event']=='entry':
            qty=e['side']*cash[k]/e['price']
            assert holding[k] is None and e['qty']==qty and e['equity']==cash[k]
            holding[k]=(e['side'],qty,e['price'],t)
        if e['event']=='exit':
            side,qty,entry,opened=holding[k]
            pnl=qty*(e['price']-entry)
            assert e['side']==side and e['entry']==entry and e['entry_ms']==opened
            assert e['pnl']==pnl and e['gross_return']==pnl/cash[k]
            cash[k]+=pnl
            assert e['equity']==cash[k]
            holding[k]=None;trades[k]+=1
    for k in roster:
        final=checkpoint['accounts'][account_id('five',k)]
        side,qty,entry,opened=holding[k] or (0,0.0,None,None)
        assert final['cash']==cash[k] and final['trades']==trades[k] and final['turnover']==2*trades[k]+abs(side)
        assert (final['position'],final['qty'],final['entry'],final['entry_ms'])==(side,qty,entry,opened)
    return len(roster)

def review(work,output):
    import numpy as np
    sys.path.insert(0,str(work))
    import qualification as q
    from reconcile import same
    models=q.arm.bind(q.BASE.parents[1]).load()
    from features import Clock
    from account import Account
    from cohort_journal import account_id
    folder=work/'private/shadow-public'
    meta=json.loads((folder/'run.json').read_bytes());start=meta['start']
    count=meta['count'];assert count==72000 and start%60000==0
    ms=1000000
    clock=Clock(*models.reference.head[42][:2])
    accounts={k:Account() for k in q.arm.ROSTER}
    timings=iter(lines(folder/'timings.jsonl'));offers=iter(lines(folder/'offers.jsonl'));inputs=iter(lines(folder/'input.jsonl'))
    durations={k:[] for k in ('capture','dequeue','inference','commit','origin_to_finish','slot_to_durable','batched_slot_to_durable','exchange_age','wire_to_receipt')}
    offered=consumed=invalid=seq_seen=overflow=accepted=matching_source=timed=acks=forecast_checks=0
    pending_commit=[];queue_min_ns=queue_max_ns=0;first_capture=last_consumer=None;prev_exec=0;last_book=None; invalidated=False
    pending=deque(); causes=Counter(); events=Counter(); gaps=[]; records={};decisions={};streak=0
    lower=[];upper=[];low_max=0;high_max=0;last_ack=-1;durable={};economic_proof=True
    per_account=Counter({k:0 for k in q.arm.ROSTER})
    inputs_verified=0
    def source_at(offer):
        nonlocal seq_seen,invalidated,last_book,last_ack,inputs_verified
        seq,cap,ok,has_quote,seen,ack,ack_seen=offer
        t=start+seq*100
        assert t*ms<=cap<(t+100)*ms and seen>=seq_seen and last_ack<=ack<=seq and ack_seen>=cap
        last_ack=ack
        while seq_seen<seen:
            item=next(inputs,None)
            if item is None:return False,None
            j,kind,rx,observed,b=item
            assert j==seq_seen and observed<=cap
            seq_seen+=1
            if kind=='invalidate':
                pending.clear();last_book=None;invalidated=True
            else:
                assert kind=='book' and b['receive_ms']==rx and b['exchange_ms']<=rx
                durations['wire_to_receipt'].append(rx-b['exchange_ms'])
                pending.append(b)
        while pending and pending[0]['receive_ms']<=t:
            last_book=pending.popleft();invalidated=False
        expected=last_book if last_book and t-last_book['exchange_ms']<=2000 else None
        assert has_quote==(expected is not None)
        inputs_verified+=1
        if not expected:causes['expired_exchange_quote' if last_book else ('after_invalidation' if invalidated else 'no_eligible_initial_book')]+=1
        return True,expected
    with (work/'private/driver.lock').open('rb') as lock,closing(ro(folder/'fixture/tmp/synthetic/shadow/paper.sqlite3')) as db:
        fcntl.flock(lock,fcntl.LOCK_SH|fcntl.LOCK_NB)
        assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
        sessions=db.execute('select started_ms,previous_checkpoint,first_slot,final_checkpoint,ended_ms,clean from sessions order by rowid').fetchall()
        assert len(sessions)==1
        economic={}
        for t,raw in db.execute('select t,payload from events order by t,account,ordinal'):economic.setdefault(t,[]).append(unpack(raw))
        saved={t:unpack(raw) for t,raw in db.execute('select t,payload from decisions order by t')}
        sql='select seq,t,at_ns,digest,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size from ticks join captures using(t) order by t'
        last=-1
        for seq,t,cap,digest,*columns in db.execute(sql):
            assert last<seq<count and t==start+seq*100 and t*ms<=cap<(t+100)*ms
            if seq!=last+1:gaps.append([last+1,seq-1])
            last=seq;book=ledger_book(columns)
            assert digest==hashlib.sha256(json.dumps((meta['generation'],seq,t,cap,book),sort_keys=True,separators=(',',':')).encode()).hexdigest()
            if book:
                assert book['exchange_ms']<=book['receive_ms']<=t and t-book['exchange_ms']<=2000
                durations['exchange_age'].append(t-book['exchange_ms'])
            else:invalid+=1
            r=next(offers,None)
            has_evidence=False
            if r is not None:
                j,stamp,ok,has_quote,seen,ack,ack_seen=r
                assert (j,stamp,ok,has_quote)==(seq,cap,True,book is not None)
                offered+=1;accepted+=1
                has_evidence,expected=source_at(r)
                if has_evidence:
                    assert expected==book
                    matching_source+=1
            if not book and not has_evidence:causes['insufficient_source_tail']+=1
            durations['capture'].append((cap-t*ms)/ms)
            trace=next(timings,None)
            action=saved.pop(t,None);features=clock.tick(t,book)
            assert (action is None)==(features is None)
            if action is not None:
                events['risk_permitted_forecasts']+=int(action['risk_allowed'])
                events['entry_vetoed_forecasts']+=int(not action['risk_allowed'])
                output_model=models.infer(features)
                assert same(features,action['features']) and all(same(output_model[k],action[k]) for k in ('predictions','heads','economic_heads','state','state_reset'))
                forecast_checks+=1;decisions[t]=action
                durations['origin_to_finish'].append(action['finished_ms']-t)
            if trace:
                i,z,began,inf,com,_,ex_times,finish,risk,finish_ns,commit_utc=trace
                assert (i,z)==(seq,cap) and began>=cap and len(ex_times)==5 and min(ex_times)>=began
                assert (action is not None)==(inf is not None)
                if action:
                    assert action['finished_ms']==finish==finish_ns//ms and action['risk_allowed']==risk and began<=finish_ns<=min(ex_times)
                    assert action['on_time']==(risk and t<=finish<t+100)
                durations['dequeue'].append((began-cap)/ms)
                if inf is not None:durations['inference'].append(inf/ms)
                pending_commit.append(t)
                if first_capture is None:first_capture=cap
                last_consumer=began
                queue_max_ns+=began-cap
                if com is not None:
                    assert commit_utc>=max(ex_times)
                    durations['commit'].append(com/ms);durations['slot_to_durable'].append((commit_utc-t*ms)/ms);durable[seq]=commit_utc
                    durations['batched_slot_to_durable'].extend((commit_utc-slot*ms)/ms for slot in pending_commit);pending_commit.clear()
                if max(ex_times)>=(t+100)*ms:events['stale_execution_slots']+=1
                for name,elapsed in zip(q.arm.ROSTER,ex_times):per_account[name]+=int(elapsed>=(t+100)*ms)
                if began>=(t+100)*ms:events['dequeued_after_slot']+=1
                # Capture is a lower timestamp bound for enqueue; consumer entry is an upper bound for dequeue.
                while upper and upper[0]<=cap:heapq.heappop(upper)
                heapq.heappush(upper,began);high_max=max(high_max,len(upper))
                if r:
                    while lower and lower[0]<=ack_seen:heapq.heappop(lower)
                    queue_min_ns+=max(0,prev_exec-ack_seen)
                    if prev_exec>ack_seen:heapq.heappush(lower,prev_exec)
                    low_max=max(low_max,1,len(lower))
                    if ack!=-1:
                        assert ack in durable and durable[ack]<=ack_seen
                        acks+=1
                prev_exec=max(max(ex_times),commit_utc or 0)
                expected=[]
                for idx,k in enumerate(q.arm.ROSTER):
                    acc=accounts[k];valid=t*ms<=ex_times[idx]<(t+100)*ms
                    if action:
                        intent=0 if acc.halted or acc.position or acc.pending_side or acc.pending_reason or acc.gap_ms is not None else action['predictions'][k]['call']
                        assert intent==action['prepared_entry_intents']['five'][k]
                    extra=[]
                    if valid and not risk and acc.pending_side:acc._missing(t,extra)
                    call=action['predictions'][k]['call'] if valid and risk and action and action['on_time'] else None
                    for e in extra+acc.step(t,book['mid'] if valid and book else None,call):
                        if e['event'] in ('entry','signal'):assert valid and risk and book
                        events[e['event']]+=1
                        expected.append(dict(**e,cohort='five',policy=k,account=account_id('five',k)))
                assert sorted(expected,key=lambda x:x['account'])==economic.pop(t,[])
                timed+=1
            else:economic_proof=False
            records[t]=book is not None
            if seq%600==0:assert t%60000==0
            consumed+=1
        assert not saved and len(records)==db.execute('select count(*) from ticks').fetchone()[0]==db.execute('select count(*) from captures').fetchone()[0]
        if economic_proof:assert not economic
        raw=db.execute("select v from meta where k='checkpoint'").fetchone()
        cp=unpack(raw[0]) if raw else {}
        match=bool(cp and economic_proof and all(accounts[k].to_dict()==cp['accounts'][account_id('five',k)] for k in accounts))
        ledger_count=verify_fill_ledger(db,q.arm.ROSTER,cp,account_id) if cp else 0
        if cp:
            assert cp['timestamp_ms']==max(records) and cp['decisions']==forecast_checks and not cp['faulted']
            assert cp['cohort_index']=={'five':{'roster':list(q.arm.ROSTER),'t0':start}}
            if economic_proof:assert match
        final_ack_path=folder/'final-ack.json'
        final_upper=[]
        if final_ack_path.is_file():
            ack=json.loads(final_ack_path.read_bytes())
            assert cp and sessions[0][-1]==1 and sessions[0][3]==cp['timestamp_ms'] and ack['seq']==last
            assert ack['seen_ns']>=max(prev_exec,durable.get(last,0),(start+last*100)*ms)
            final_upper=[(ack['seen_ns']-slot*ms)/ms for slot in pending_commit]
        tail_offers=list(offers);tail_timings=list(timings)
        prev_tail=last
        for t in tail_offers:
            assert prev_tail<t[0]<count
            prev_tail=t[0]
            source_at(t)
            overflow+=int(not t[2]);accepted+=int(t[2])
        offered+=len(tail_offers)
    last_t=max(records,default=start-100)
    prod=q.BASE.parents[1]/'experiments/gate_moe_forward_five/production'
    g=prod/json.loads((prod/'generation.json').read_bytes())['folder']
    with closing(ro(g/'paper.sqlite3')) as db:
        stop=min(start+count*100-100,last_t)
        acts={t:unpack(b) for t,b in db.execute('select t,payload from decisions where t between ? and ? order by t',(start-60000,stop))}
        pairs=Counter()
        diffs=[]
        for t,shadow in decisions.items():
            original=acts.get(t)
            if original is None:continue
            pairs['common_origin']+=1
            eq=same(shadow['features'],original['features'])
            def prior(a,rows):
                if a['state_reset']:return models.hmm.pi
                return np.asarray(rows[t-60000]['state'])@models.hmm.transition
            ep=np.array_equal(prior(shadow,decisions),prior(original,acts))
            pairs['same_prior']+=int(ep)
            pairs['same_inputs']+=int(eq)
            pairs['identical_state']+=int(same(shadow['state'],original['state']))
            pairs['same_inputs_and_prior']+=int(eq and ep)
            stateless=all(same(shadow['predictions'][k],original['predictions'][k]) for k in ('VOL','NET','FIX','GATE'))
            full=all(same(shadow[field],original[field]) for field in ('predictions','heads','economic_heads','state'))
            pairs['stateless_all_equal']+=int(stateless)
            pairs['full_equal']+=int(full)
            pairs['both_finished_in_100ms']+=int(all(0<=a['finished_ms']-t<100 for a in (shadow,original)))
            if eq:assert stateless
            if eq and ep:assert full
            pairs['identical_calls']+=int(all(shadow['predictions'][k]['call']==original['predictions'][k]['call'] for k in q.arm.ROSTER))
            diffs.append(abs(shadow['predictions']['REG']['direction']-original['predictions']['REG']['direction']))
        types=Counter();post=Counter();seen_status=Counter();paired_schedule=Counter()
        with (output/'minutes.csv').open('w') as f:
            w=csv.writer(f);w.writerow(['scheduled_utc','elapsed_minute','post_initial_warmup','shadow_status','production_status_within_observed_shadow_prefix'])
            for m in range(120):
                t=start+m*60000;act=decisions.get(t)
                if t>last_t:k='unobserved_after_cutoff'
                elif act:
                    assert set(act['predictions'])==set(q.arm.ROSTER)
                    k='timely' if 0<=act['finished_ms']-t<100 else 'late'
                elif m<30:k='initial_warmup'
                elif t not in records:k='capture_missing'
                elif not all(records.get(i,False) for i in range(t-1800000,t+1,100)):k='broken_lookback'
                else:k='missing_eligible_decision'
                p=acts.get(t)
                prod_state='outside_comparison' if t>last_t else ('absent' if not p else ('timely' if len(p['predictions'])==5 and 0<=p['finished_ms']-t<100 else 'late_or_partial'))
                w.writerow([utc(t),m,int(m>=30),k,prod_state])
                if t<=last_t:
                    paired_schedule['both_timely' if k=='timely' and prod_state=='timely' else 'shadow_only_timely' if k=='timely' else 'production_only_timely' if prod_state=='timely' else 'neither_timely']+=1
                types[k]+=1;seen_status[prod_state]+=1
                if m>=30:post[k]+=1
        assert sum(types.values())==120 and sum(post.values())==90
    span=max(1,(last_consumer or 0)-(first_capture or 0))
    result=dict(final_close_slot_durability_upper_bounds=percentile(final_upper),fill_ledger_accounts_verified=ledger_count,verified_offer_quotes=inputs_verified,per_account_late_execution_slots=per_account,paired_timely_schedule=paired_schedule,queue_traced_seconds=span/1e9,queue_mean_utilization_pct_bounds=[100*queue_min_ns/(8*span),min(100,100*queue_max_ns/(8*span))],pending_without_commit_timestamp=len(pending_commit),start=utc(start),end_exclusive=utc(start+7200000),last_committed=utc(last_t),committed_slots=consumed,omitted_inside_prefix=gaps,absent_after_cutoff=count-last-1,
        observed_offers=offered,overflow_observed=overflow,offered_but_uncommitted=accepted-consumed if offered>=consumed else None,uncommitted_trace_rows=len(tail_timings),
        invalid_slots=invalid,invalid_class=causes,exact_source_verified=matching_source,accounting_verified_slots=timed,accounting_checkpoint_equal=match,unique_durable_ticks=True,
        frozen_forecasts_and_hmm_verified=forecast_checks,clean_close=bool(sessions[0][-1]),observed_nonnegative_acks_verified=acks,final_producer_ack=(folder/'final-ack.json').exists(),
        events=events,latencies={k:percentile(v) for k,v in durations.items()},queue_high_water_bounds=[low_max,min(8,high_max)],queue_capacity=8,
        all_minutes=types,post_warmup_minutes=post,production_on_shadow_prefix=seen_status,paired=pairs,max_common_REG_direction_delta=max(diffs,default=None))
    (output/'metrics.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:result[k] for k in ('last_committed','committed_slots','all_minutes','paired','accounting_checkpoint_equal','queue_high_water_bounds')}))
if __name__=='__main__':review(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
