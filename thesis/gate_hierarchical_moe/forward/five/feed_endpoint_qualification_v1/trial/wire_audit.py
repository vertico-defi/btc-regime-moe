"""Identify app silence, server timestamp spacing, reconnect exclusions and post-handoff sensitivity."""
from bisect import bisect_right
from collections import Counter,defaultdict
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import metrics as m

def fit(k,frames,start,end):
    events=[];bad=defaultdict(list);classification=Counter();last={};wire_pairs=[];stale_intervals=Counter();source_gaps=[]
    packet_ids=set();repeat_packet_ids=0
    for part,ep,r,out,body in m.messages(k):
        key=part,ep
        if not start<=r<end:continue
        if out=='disconnect':
            events.append((r,'disconnect',key));classification[body]+=1;continue
        pkt=json.loads(body);d=pkt.get('result',{})
        events.append((r,out,key))
        if not isinstance(d,dict) or 't' not in d:continue
        stamp=d['t'];uid=d.get('u',d.get('lastUpdateId'));env=pkt.get('time_ms')
        identity=(key,uid,stamp)
        repeat_packet_ids+=identity in packet_ids;packet_ids.add(identity)
        before=last.get(key)
        if out.startswith('reject'):
            bad['source_age'].append(r-stamp)
            if before:bad['rejected_id_minus_prior'].append(uid-before[3]);bad['rejected_time_minus_prior'].append(stamp-before[2])
        if out!='accepted':continue
        if before:
            receiptgap=r-before[0];bookgap=stamp-before[2];servergap=env-before[1] if env and before[1] else None
            if servergap is not None:wire_pairs.append((receiptgap,servergap,bookgap))
            if receiptgap>2000:source_gaps.append((before[0],r))
        last[key]=(r,env,stamp,uid)
    times=[x[0] for x in events]
    for t in range(start,end,100):
        f=frames.get(t);q=f[3] if f else None
        if q and t-q['exchange_ms']<=2000:continue
        j=bisect_right(times,t)-1
        if not f:why='no_capture_frame'
        elif j<0:why='no_wire_evidence_yet'
        else:
            r,out,_=events[j]
            if out=='disconnect':why='disconnected_after_'+(events[j-1][1] if j and events[j-1][1].startswith('reject') else 'timeout_or_transport')
            elif out=='subscribed':why='awaiting_first_accepted_book'
            elif out=='accepted':why='no_new_app_update_before_expiry' if t-r>=1500 else 'accepted_book_expired_or_invalidated'
            else:why=out
        stale_intervals[why]+=1
    return dict(repeated_update_ids_and_times_seen_before_filter=repeat_packet_ids,raw_rejections={k:m.stats(v) for k,v in bad.items()},disconnect_reasons=classification,
        continuous_receipt_gaps_over_2s=sum(a>2000 for a,b,c in wire_pairs),
        also_server_envelope_gap_over_2s=sum(a>2000 and b>2000 for a,b,c in wire_pairs),
        also_book_timestamp_gap_over_2s=sum(a>2000 and c>2000 for a,b,c in wire_pairs),
        server_envelope_interval_ms=m.stats([b for a,b,c in wire_pairs]),
        receipt_minus_envelope_interval_ms=m.stats([a-b for a,b,c in wire_pairs]),
        missing_slots_disjoint=stale_intervals)
def run():
    p=json.loads((m.PRIVATE/'window.json').read_bytes());start,end=p['start'],p['end'];out={}
    with m.ro(m.PRIVATE/'D2.db') as d:edge=d.execute('select min(t) from frame').fetchone()[0]
    for k in 'ABCD':
        f=m.load_frames(k,start,end)
        out[k]=dict(corrected_common_suffix=m.grid({t:v for t,v in f.items() if t>=edge},edge,end))
        if k!='A':out[k]['wire']=fit(k,f,start,end)
    # A and B have identical subscriptions. Assess how often both lack a two-second book at once.
    grids={k:{t for t,v in m.load_frames(k,start,end).items() if v[3] and t-v[3]['exchange_ms']<=2000} for k in 'ABCD'}
    overlap=Counter(''.join(k for k in 'ABCD' if t in grids[k]) or 'none' for t in range(start,end,100))
    mins=[t for t in range(start,end,100) if not t%60000]
    out['same_slot_sources']=overlap
    out['any_source_fresh_endpoint_count']=sum(any(t in good for good in grids.values()) for t in mins)
    return out
if __name__=='__main__':(m.PRIVATE/'wire-audit.json').write_text(json.dumps(run(),indent=2))
