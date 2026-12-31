"""Reconcile a closed shadow journal with its independently recorded receive and execution histories."""
from collections import deque
from contextlib import closing,ExitStack
from decimal import Decimal
import hashlib,json
from pathlib import Path
import sys
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out))
import qualification as qualification
arm=qualification.arm
from reconcile import db_read,same,unpack
def rows(stream):
    for line in stream:
        assert line.endswith('\n')
        yield json.loads(line)

def audit(folder,model,meta,*,journal=None,timing_file=None):
    from account import Account
    from cohort_journal import account_id
    from features import Clock
    model.hmm.q=model.hmm.t=None
    feature=Clock(*model.reference.head[42][:2])
    accounts={p:Account() for p in arm.ROSTER}
    recent=deque()
    last_book=None
    source_count=offered=accepted=invalid=overflow=timely=ev_count=decisions=late_exec=0
    durable={}
    previous_ack=-1
    current_timing=None
    last_seq=-1
    last_commit=None
    pub=journal or folder/'fixture/tmp/synthetic/shadow/paper.sqlite3'
    with closing(db_read(pub)) as db,ExitStack() as stack:
        def records(n):return rows(stack.enter_context((folder/n).open()))
        inputs=records('input.jsonl');timings=rows(stack.enter_context((timing_file or folder/'timings.jsonl').open()))
        ticks=iter(db.execute('select seq,t,at_ns,digest,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size from ticks join captures using(t) order by t'))
        actions={t:unpack(raw) for t,raw in db.execute('select t,payload from decisions')}
        economic={}
        for t,raw in db.execute('select t,payload from events order by t,account,ordinal'):economic.setdefault(t,[]).append(unpack(raw))
        for seq,cap,ok,has_quote,seen,ack,ack_seen in records('offers.jsonl'):
            t=meta['start']+seq*100
            assert last_seq<seq<meta['count'] and t*arm.MS<=cap<(t+100)*arm.MS and source_count<=seen
            offered+=1;last_seq=seq
            while source_count<seen:
                j,kind,received,observed,book=next(inputs)
                assert j==source_count and observed<=cap
                if kind=='invalidate':
                    recent.clear();last_book=None
                else:
                    assert kind=='book' and book['receive_ms']==received and book['exchange_ms']<=received
                    recent.append(book)
                source_count+=1
            while recent and recent[0]['receive_ms']<=t:last_book=recent.popleft()
            book=last_book if last_book and t-last_book['exchange_ms']<=2000 else None
            assert has_quote==(book is not None)
            assert previous_ack<=ack<=seq and ack_seen>=cap
            previous_ack=ack
            if not ok:
                assert ack==-1 or ack in durable and durable[ack]<=ack_seen
                overflow+=1
                continue
            accepted+=1;invalid+=int(book is None)
            i,slot,at,digest,ex,rx,uid,b,bs,a,az=next(ticks)
            assert (i,slot,at)==(seq,t,cap)
            normalized=None if uid is None else dict(exchange_ms=ex,receive_ms=rx,id=int(uid),bid=b,bid_size=bs,ask=a,ask_size=az,mid=str((Decimal(a)+Decimal(b))/2))
            assert normalized==book
            payload=(meta['generation'],seq,t,cap,book)
            assert digest==hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()
            j,stamp,began,_,_,_,exec_at,finish,risk,finish_ns,committed=next(timings)
            assert (j,stamp)==(seq,cap) and began>=cap and len(exec_at)==5 and min(exec_at)>=began
            if committed is not None:
                assert committed>=max(exec_at)
                last_commit=t
                durable[seq]=committed
            assert ack==-1 or ack in durable and durable[ack]<=ack_seen
            current_timing=exec_at
            features=feature.tick(t,book)
            action=actions.pop(t,None)
            assert (features is not None)==(action is not None)
            if action is not None:
                prediction=model.infer(features)
                assert same(features,action['features']) and all(same(prediction[k],action[k]) for k in ('predictions','heads','economic_heads','state','state_reset'))
                assert finish==finish_ns//arm.MS==action['finished_ms'] and began<=finish_ns<=min(exec_at)
                assert t<=finish and action['on_time']==(risk and finish<t+100) and action['risk_allowed']==risk
                timely+=int(finish<t+100);decisions+=1
            expected=[]
            for idx,key in enumerate(arm.ROSTER):
                account=accounts[key]
                if action:
                    intended=0 if account.halted or account.position or account.pending_side or account.pending_reason or account.gap_ms is not None else action['predictions'][key]['call']
                    assert action['prepared_entry_intents']['five'][key]==intended
                on_time=t*arm.MS<=exec_at[idx]<(t+100)*arm.MS
                mid=book['mid'] if on_time and book else None
                call=action['predictions'][key]['call'] if on_time and action and risk and action['on_time'] else None
                extra=[]
                if on_time and not risk and account.pending_side:account._missing(t,extra)
                for e in extra+account.step(t,mid,call):
                    if e['event'] in ('entry','signal'):assert on_time and risk and mid is not None
                    expected.append(dict(**e,cohort='five',policy=key,account=account_id('five',key)))
            assert sorted(expected,key=lambda x:x['account'])==economic.pop(t,[])
            ev_count+=len(expected)
            late_exec+=int(max(exec_at)>=(t+100)*arm.MS)
        assert not actions and not economic and next(ticks,None) is None and next(timings,None) is None
        cp=unpack(db.execute("select v from meta where k='checkpoint'").fetchone()[0])
        assert all(cp['accounts'][account_id('five',k)]==v.to_dict() for k,v in accounts.items()) and not cp['faulted']
        assert cp['cohort_index']=={'five':{'roster':list(arm.ROSTER),'t0':meta['start']}}
        assert cp['decisions']==decisions and db.execute('pragma integrity_check').fetchone()==('ok',)
        final=json.loads((folder/'final-ack.json').read_bytes())
        assert final['seq']==(cp['timestamp_ms']-meta['start'])//100 and final['seen_ns']>=max(current_timing)
        assert cp['timestamp_ms']>=last_commit and db.execute('select clean,final_checkpoint from sessions order by rowid desc limit 1').fetchone()==(1,cp['timestamp_ms'])
    return dict(scheduled_slots=meta['count'],capture_omissions=meta['count']-offered,overflow=overflow,invalid_books=invalid,committed=accepted,
                accounted_events=ev_count,eligible_batches=decisions,timely_batches=timely,stale_execution_slots=late_exec,accounting_reconciled=True,durable_ack_reconciled=True)
