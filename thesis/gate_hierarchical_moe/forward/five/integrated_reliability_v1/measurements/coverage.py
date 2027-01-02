"""Attribute the previously reported interval using only immutable committed frame fields."""
from pathlib import Path
from collections import Counter
import json,sqlite3,statistics
from contextlib import closing
BASE=Path(__file__).resolve().parent
def measure(db,start,end):
    counts=Counter();prev_t=start-100;stream=None;last=None;commit_offsets=[];receipt_gaps=[];last_rx=None;paired=[];network_age=[];last_book=None;last_ordinal=None
    n=0;books=set();accepted=0;prior_a=0;epoch=None;initial_absent=0;prior_r=0
    for t,cap,s,e,b,a,r in db.execute('select * from frame where t between ? and ? order by t',(start,end)):
        gap=(t-prev_t)//100-1
        if s!=stream:
            counts['absent_before_start' if stream is None else 'absent_across_restart']+=gap
            stream=s;epoch=e;last=None;last_rx=None;last_book=None;last_ordinal=None;prior_a=0;prior_r=0
        else:counts['absent_within_stream']+=gap
        if e!=epoch:last=None;epoch=e;counts['epoch_transitions']+=1
        counts['reconnects']+=r-prior_r;prior_r=r
        accepted+=a-prior_a;prior_a=a
        offset=cap-t*10**6
        assert 0<=offset<100*10**6
        commit_offsets.append(offset/1e6)
        if b:
            q=json.loads(b);assert q['exchange_ms']<=q['receive_ms']<=t<=q['exchange_ms']+2000
            counts['fresh']+=1;counts['vetoed_fresh']+=bool(q.get('capture_entry_veto'));counts['pause_markers']+=bool(q.get('capture_pause'))
            if (s,q['id']) not in books:
                if last_rx is not None:receipt_gaps.append(q['receive_ms']-last_rx)
                if last_book is not None:
                    dx=q['exchange_ms']-last_book['exchange_ms'];dr=q['receive_ms']-last_rx
                    if a==last_ordinal+1:paired.append((dx,dr))
                network_age.append(q['receive_ms']-q['exchange_ms'])
                last_book=q;last_ordinal=a;last_rx=q['receive_ms'];books.add((s,q['id']))
            last=q
        elif last is None:counts['empty_before_first_book']+=1
        elif t-last['exchange_ms']>2000:counts['empty_after_expiry']+=1
        else:counts['empty_other']+=1
        n+=1;prev_t=t
    counts['absent_suffix']=(end-prev_t)//100
    total=(end-start)//100+1
    assert n+sum(v for k,v in counts.items() if k.startswith('absent_'))==total
    return dict(scheduled=total,persisted=n,partition=dict(counts),unique_persisted_books=len(books),accepted=accepted,
                sample_offset_ms_median=statistics.median(commit_offsets),sample_offset_ms_max=max(commit_offsets),
                paired_successive_ordinals=len(paired),paired_exchange_gaps_over_2s=sum(x>2000 for x,y in paired),
                paired_both_gaps_over_2s=sum(min(x,y)>2000 for x,y in paired),max_paired_exchange_gap_ms=max(x for x,y in paired),
                exchange_to_receive_ms_median=statistics.median(network_age),exchange_to_receive_ms_max=max(network_age),
                sampled_receipt_gaps_over_2s=sum(x>2000 for x in receipt_gaps),max_sampled_receipt_gap_ms=max(receipt_gaps))
if __name__=='__main__':
    db=BASE.parent/'operations_20270101/state/capture.sqlite3'
    with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as cx:
        print(json.dumps(measure(cx,1798889144900,1798890293100),indent=2))
