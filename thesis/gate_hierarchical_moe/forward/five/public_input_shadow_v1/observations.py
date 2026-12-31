"""Aggregate the two independent subscriptions over the common committed slot interval."""
from collections import Counter
from contextlib import closing
from datetime import datetime
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from review_trial import ro,lines
def main(work):
    private=work/'private'
    output=private/'public-review'
    run=private/'shadow-public'
    meta=json.loads((run/'run.json').read_bytes())
    sys.path.insert(0,str(work))
    from storage import g
    start=meta['start']
    sql='select t,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size from ticks where t between ? and ? order by t'
    with closing(ro(run/'fixture/tmp/synthetic/shadow/paper.sqlite3')) as shadow,closing(ro(g/'paper.sqlite3')) as prod:
        last,=shadow.execute('select max(t) from ticks').fetchone()
        end=last if last is not None else start-100
        prows=iter(prod.execute(sql,(start,end)))
        srows=iter(shadow.execute(sql,(start,end)))
        count=Counter()
        unavailable={k:[] for k in ('production','shadow')}
        def append(ranges,t):
            if ranges and ranges[-1][1]+100==t:ranges[-1][1]=t
            else:ranges.append([t,t])
        s=next(srows,None);p=next(prows,None)
        for t in range(start,end+1,100):
            sb=bool(s and s[0]==t);pb=bool(p and p[0]==t)
            def valid(row,present):return present and row[1] is not None and row[1]<=row[2]<=t and t-row[1]<=2000 and all(x is not None for x in row[3:])
            sv,pv=valid(s,sb),valid(p,pb)
            count['scheduled_comparable_slots']+=1
            if not sv:append(unavailable['shadow'],t)
            if not pv:append(unavailable['production'],t)
            count['shadow_missing_capture']+=int(not sb)
            count['production_missing_capture']+=int(not pb)
            count['shadow_recorded_invalid']+=int(sb and not sv)
            count['production_recorded_invalid']+=int(pb and not pv)
            count['both_valid']+=int(sv and pv)
            if sv and pv:
                # The two websocket readers timestamp receipts independently.
                count['same_exchange_l1']+=int(s[1]==p[1] and s[3:]==p[3:])
            count['shadow_only_valid']+=int(sv and not pv)
            count['production_only_valid']+=int(pv and not sv)
            count['neither_valid']+=int(not pv and not sv)
            if sb:s=next(srows,None)
            if pb:p=next(prows,None)
        assert s is None and p is None
    def gaps(ranges):
        lengths=[(b-a+100)//100 for a,b in ranges]
        return dict(runs=len(lengths),slots=sum(lengths),longest_slots=max(lengths,default=0))
    def feed(path,lower,upper):
        rows=[r for r in lines(path) if lower<=r['utc_ms']<=upper]
        return {'events':dict(Counter(r['event'] for r in rows)),'reconnect_reasons':dict(Counter(r.get('error_type','unspecified') for r in rows if r['event']=='reconnect'))}
    result=dict(slots=dict(count),invalid_or_absent_runs={k:gaps(v) for k,v in unavailable.items()},
                production_feed=feed(g/'feed_events.jsonl',start,end),
                shadow_feed=feed(run/'feed.jsonl',start-30000,end+10000))
    stats=run/'source-result.json'
    if stats.is_file():
        value=json.loads(stats.read_bytes());result['source_result']={k:value[k] for k in ('accepted','reconnects','last_error') if k in value}
    (output/'observations.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
