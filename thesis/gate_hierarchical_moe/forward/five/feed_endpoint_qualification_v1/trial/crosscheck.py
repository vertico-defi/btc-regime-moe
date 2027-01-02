"""Chronological raw-message, committed frame and independent REST corroboration."""
from bisect import bisect_left,bisect_right
from collections import Counter
import json
from decimal import Decimal
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import metrics as m
def certify(k,frame):
    depth={};aid={};book_by_key={};counts=Counter()
    for part,ep,r,out,body in m.messages(k):
        if out!='accepted':continue
        d=json.loads(body)['result'];key=(part,ep)
        if k=='B':levels=(d['bids'][0],d['asks'][0]);uid=d['lastUpdateId']
        elif k=='C':levels=([d['b'],d['B']],[d['a'],d['A']]);uid=d['u']
        else:
            uid=d['u']
            if d.get('full') is True:
                depth[key]=[{},{}];counts['full_snapshots']+=1
            else:
                assert key in depth and d['U']==aid[key]+1 and uid>=d['U']
                counts['linked_deltas']+=1
            for values,side in zip(('b','a'),depth[key]):
                for price,qty in d.get(values,[]):
                    price,qty=Decimal(price),Decimal(qty)
                    if qty:side[price]=qty
                    else:side.pop(price,None)
            bids,asks=depth[key];bp,ap=max(bids),min(asks);levels=([bp,bids[bp]],[ap,asks[ap]])
            # Never keep an unadvertised deeper level after the best 50 are established.
            depth[key]=[{p:bids[p] for p in sorted(bids)[-50:]},{p:asks[p] for p in sorted(asks)[:50]}]
            aid[key]=uid
        sig=tuple(Decimal(v) for side in levels for v in side)
        assert 0<sig[0]<sig[2] and min(sig[1],sig[3])>0 and d['t']<=r<=d['t']+2000
        book_by_key[(part,ep,r,d['t'],uid)]=sig
    for t,(_,part,ep,q,_,__) in frame.items():
        if q:
            assert q['exchange_ms']<=q['receive_ms']<=t<=q['exchange_ms']+10000
            assert book_by_key[part,ep,q['receive_ms'],q['exchange_ms'],q['id']]==m.signature(q)
            counts['nonnull_frames_verified']+=1
    counts['accepted_raw_keys']=len(book_by_key)
    return dict(counts)
def rest_samples():
    result=[]
    for r in map(json.loads,(m.PRIVATE/'observe.jsonl').read_text().splitlines()):
        if 'rest' in r:result.append((r['at'],r['rest_received'],r['rest'],'occasional'))
    for pair in map(json.loads,(m.PRIVATE/'rest-pairs.jsonl').read_text().splitlines()):
        for a,b,raw in pair:
            if 'id' in raw:result.append((a,b,raw,'paired'))
    for r in map(json.loads,(m.PRIVATE/'rest-endpoints.jsonl').read_text().splitlines()):
        if 'book' in r:result.append((r['sent'],r['received'],r['book'],'aligned'))
    return sorted(result,key=lambda r:r[0])
def corroborate(rec,allrest):
    # Compare one REST reply taken wholly within a gap on this exact connection.
    by_receive=sorted(rec,key=lambda x:x[1]);times=[r[1] for r in by_receive];counts=Counter();ages=[]
    for sent,received,book,kind in allrest:
        i=bisect_right(times,sent)-1
        if not (0<=i<len(times)-1):continue
        a,b=by_receive[i:i+2]
        if a[0]!=b[0] or b[1]<=received or sent-a[2]<=2000:continue
        counts['rest_exchange_during_stale_gap']+=1
        if not a[2]<book['update']<b[2] or not a[3]<book['id']:continue
        counts['rest_time_bracket_newer_than_prior_ws_id']+=1
        xs=tuple(Decimal(x) for x in [*book['bids'][0],*book['asks'][0]])
        counts['rest_time_bracket_changed_top']+=xs!=a[4]
        counts['rest_time_bracket_changed_price']+=xs[::2]!=a[4][::2]
        if book['id']>b[3]:
            counts['next_ws_id_still_behind_rest']+=1
            continue
        counts['bracketed_changed_exchange_id']+=1
        counts['bracketed_changed_top']+=xs!=a[4]
        counts['bracketed_price_changed']+=xs[::2]!=a[4][::2]
        if b[5] is not None and b[5]==a[3]+1 and a[3]<book['id']<=b[3]:counts['within_contiguous_obu_batch']+=1
        ages.append(sent-a[2])
    return dict(counts=counts,age_at_request_ms=m.stats(ages))
def run(start,end):
    allrest=rest_samples();out={}
    for k in 'ABCD':
        frames=m.load_frames(k,start,end)
        if k=='A':
            records,_=m.tape(frames);report={}
        else:
            report=certify(k,frames);_,records,_=m.by_wire(k,frames)
        report['rest']=corroborate(records,allrest);out[k]=report
    aligned=[]
    for r in map(json.loads,(m.PRIVATE/'rest-endpoints.jsonl').read_text().splitlines()):
        t=r['origin'];b=r.get('book')
        valid=bool(b and b['update']<=b['current'] and b['update']<=r['received']<=t and t-b['update']<=2000)
        aligned.append(dict(t=t,valid=valid,age_ms=t-b['update'] if b else None,
                            local_receipt_offset_ms=r.get('received',t)-t))
    out['aligned_rest']=dict(attempts=len(aligned),valid=sum(v['valid'] for v in aligned),
           ages=m.stats([v['age_ms'] for v in aligned if v['age_ms'] is not None]),
           receipt_offset=m.stats([v['local_receipt_offset_ms'] for v in aligned]),
           longest_valid_endpoints=max((g[-1] for g in m.runs([v['t'] for v in aligned if v['valid']],60000)),default=0))
    out['rest_server_clock']=dict(samples=len(allrest),local_receipt_minus_server_current_ms=m.stats([b-d['current'] for a,b,d,k in allrest]),
                                  current_before_request=sum(d['current']<a for a,b,d,k in allrest))
    return out
if __name__=='__main__':
    p=json.loads((m.PRIVATE/'window.json').read_text())
    (m.PRIVATE/'crosscheck.json').write_text(json.dumps(run(p['start'],p['end']),indent=2))
