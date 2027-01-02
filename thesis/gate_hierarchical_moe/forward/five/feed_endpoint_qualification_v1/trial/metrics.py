"""Aggregate committed capture, independent public-wire evidence and prospective model receipts."""
from collections import Counter,defaultdict
from contextlib import closing
from decimal import Decimal
from itertools import groupby
from pathlib import Path
import gzip,json,math,sqlite3,statistics,sys,time,zlib
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from collect45 import PRIVATE,PROJECT
from feeds import Adapter
H=HERE.parent
MIN=60000
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
def stats(a):
    if not a:return dict(n=0)
    a=sorted(a)
    return dict(n=len(a),median=statistics.median(a),p95=a[math.ceil(.95*len(a))-1],p99=a[math.ceil(.99*len(a))-1],max=a[-1])
def percent(n,d):return round(n*100/d,4) if d else None
def signature(q):return tuple(Decimal(q[k]) for k in ('bid','bid_size','ask','ask_size'))
def production_tape():
    archived=PRIVATE/'A.window.db'
    return archived if archived.exists() else H/'operations_20270101/state/capture.sqlite3'
def parts(key):return ['A'] if key=='A' else ['D','D2','D3'] if key=='D' else [key,key+'3']
def load_frames(key,start,end):
    frame={}
    for s in parts(key):
        db=production_tape() if s=='A' else PRIVATE/(s+'.db')
        if not db.exists():continue
        with closing(ro(db)) as cx:
            cx.execute('begin')
            sql='select t,capture_ns,stream,epoch,quote,accepted,reconnects from frame' if s=='A' else "select t,captured,'"+s+"',epoch,q,null,null from frame"
            for t,cap,gen,ep,raw,a,r in cx.execute(sql+' where t>=? and t<? order by t',(start,end)):
                if t in frame or not t*10**6<=cap<(t+100)*10**6:raise ValueError('capture time or overlap')
                q=json.loads(raw) if raw else None
                if q and not q['exchange_ms']<=q['receive_ms']<=t:raise ValueError('noncausal frame')
                frame[t]=(cap,gen,ep,q,a,r)
    return frame
def runs(times,step=100):
    groups=[]
    for _,g in groupby(enumerate(sorted(times)),lambda it:it[1]-step*it[0]):
        v=[t for _,t in g];groups.append([v[0],v[-1],len(v)])
    return groups
def grid(frame,start,end):
    good=[];new=[];carried=[];live=[];endpoint=[];unknown=0;counts=Counter();ages=[]
    for t,(cap,gen,ep,q,_,__) in frame.items():
        counts[gen]+=1
        if q and t-q['exchange_ms']<=2000:
            good.append(t);ages.append(t-q['exchange_ms'])
            (new if q['receive_ms']>t-100 else carried).append(t)
            if t%MIN==0:endpoint.append(t)
    rr=runs(good);total=(end-start+99)//100;missing=runs(set(range(start,end,100))-set(good))
    return dict(scheduled=total,persisted=len(frame),absent=total-len(frame),fresh=len(good),fresh_pct=percent(len(good),total),
        received_in_slot=len(new),prior_received_fresh=len(carried),expired_or_no_book=len(frame)-len(good),
        origins=len([t for t in range(start,end,100) if t%MIN==0]),valid_minute_endpoints=len(endpoint),
        longest_uninterrupted_fresh_slots=max([v[2] for v in rr],default=0),fresh_runs=len(rr),
        unavailable_run_ms=stats([g[2]*100 for g in missing]),age_ms=stats(ages),
        capture_offset_ms=stats([(v[0]-t*10**6)/1e6 for t,v in frame.items()]),generation_count=len(counts))
def messages(key):
    for name in parts(key):
        f=PRIVATE/(name+'.jsonl.gz')
        if not f.exists():continue
        with gzip.open(f,'rt') as raw:
            try:
                for line in raw:
                    r,e,out,body=json.loads(line);yield name,e,r,out,body
            except EOFError:
                # The final analysis rejects a truncated stream. Partial monitoring permits an open member.
                if (PRIVATE/(name+'.end')).exists():raise

def by_wire(k,frame):
    from feeds_initial import Adapter as Initial
    records=[];states={};counts=Counter();reasons=Counter();discs=Counter();accepted={};same=changed=empty=0;cross=0
    for name,e,r,out,body in messages(k):
        key=(name,e)
        if out=='disconnect':discs[body]+=1;continue
        counts['raw']+=1;counts['payload_bytes']+=len(body.encode())
        if key not in states:states[key]=(Initial if name=='D' else Adapter)(k)
        try:
            src=json.loads(body);result,q=states[key].accept(src,r)
        except Exception as exc:
            result='reject:'+type(exc).__name__+':'+str(exc);q=None
        if result!=out:raise ValueError('raw replay differs from saved classification: '+out+' / '+result)
        if result.startswith('reject:'):reasons[result[7:]]+=1;counts['rejected']+=1
        else:counts[result]+=1
        if q is None:continue
        d=src['result'];sig=signature(q)
        if records and records[-1][0]==key:
            if records[-1][4]==sig:same+=1
            else:changed+=1
        if k=='D' and not d.get('full') and not d.get('a') and not d.get('b'):empty+=1
        ident=(q['id'],q['exchange_ms'])
        if ident in accepted and accepted[ident]!=sig:cross+=1
        accepted[ident]=sig
        records.append((key,r,q['exchange_ms'],q['id'],sig,d.get('U'),bool(d.get('full'))))
    a=intervals(records)
    return dict(counts=dict(counts),rejection_reasons=dict(reasons),disconnect_reasons=dict(discs),
                unchanged_l1=same,changed_l1=changed,empty_contiguous_depth_deltas=empty,
                conflicting_same_id=cross,**a),records,accepted
def tape(frame):
    records=[];seen=set();accepted={};before=None;last=None
    for t,(cap,gen,ep,q,a,r) in sorted(frame.items()):
        if not q:continue
        key=(gen,ep);ident=(key,q['id'],q['exchange_ms'])
        if ident in seen:continue
        seen.add(ident);sig=signature(q);accepted[(q['id'],q['exchange_ms'])]=sig
        records.append((key,q['receive_ms'],q['exchange_ms'],q['id'],sig,None,False))
    return records,accepted
def intervals(records):
    pairs=[(a,b) for a,b in zip(records,records[1:]) if a[0]==b[0]]
    x=[b[2]-a[2] for a,b in pairs];rx=[b[1]-a[1] for a,b in pairs];ids=[b[3]-a[3] for a,b in pairs]
    seq=[b[5]==a[3]+1 for a,b in pairs if b[5] is not None and not b[6]]
    every=list(zip(records,records[1:]))
    return dict(receipt_interval_including_reconnect_ms=stats([b[1]-a[1] for a,b in every]),
                exchange_interval_including_reconnect_ms=stats([b[2]-a[2] for a,b in every]),
                reconnect_receipt_gap_ms=stats([b[1]-a[1] for a,b in every if a[0]!=b[0]]),
                exchange_interval_ms=stats(x),receipt_interval_ms=stats(rx),transport_age_ms=stats([r[1]-r[2] for r in records]),
                id_delta=stats(ids),nonunit_id_steps=sum(v!=1 for v in ids),depth_delta_links=len(seq),bad_depth_links=seq.count(False),
                long_exchange_gaps=sum(v>2000 for v in x),long_receipt_gaps=sum(v>2000 for v in rx),
                long_receive_gaps_unit_id_step=sum(b[1]-a[1]>2000 and b[3]==a[3]+1 for a,b in pairs),
                long_receive_gaps_same_top=sum(b[1]-a[1]>2000 and b[4]==a[4] for a,b in pairs),
                both_over_2s=sum(v>2000 and w>2000 for v,w in zip(x,rx)),long_gap_ms=stats([v for v in x if v>2000]))
def spectrum(records,start,end):
    import numpy as np
    # Compare separated time blocks to distinguish a stable cadence from an incidental spectral peak.
    def calc(lo,hi):
        a=np.zeros((hi-lo)//100)
        for _,_,x,*rest in records:
            i=(x-lo)//100
            if 0<=i<len(a):a[i]+=1
        a-=a.mean()
        if not np.any(a):return {}
        f=np.fft.rfftfreq(len(a),.1);v=np.abs(np.fft.rfft(a*np.hanning(len(a))))**2
        select=(f>=1/30)&(f<=1/2)
        ix=np.flatnonzero(select)[np.argmax(v[select])]
        corr=np.correlate(a[:min(4000,len(a))],a[:min(4000,len(a))],mode='full')
        mid=len(corr)//2;lag=20+np.argmax(corr[mid+20:mid+151])
        return dict(peak_period_seconds=round(1/f[ix],3),peak_to_band_median=round(v[ix]/max(1e-12,float(np.median(v[select]))),2),
            autocorr_lag_seconds=lag/10,autocorr=round(float(corr[mid+lag]/corr[mid]),3))
    width=(end-start)//300*100
    return dict(full=calc(start,end),thirds=[calc(start+i*width,start+(i+1)*width) for i in range(3)])
def load_predictions():
    out={}
    for path in (PRIVATE/'forecast.jsonl',PRIVATE/'forecast-continuation.jsonl',PRIVATE/'forecast-cold.jsonl'):
        if path.exists():
            for r in map(json.loads,path.read_text().splitlines()):
                key=(r['source'],r['t'])
                if key in out and not (path.name=='forecast-cold.jsonl' and out[key]['cap'] is None and all(not v['predictions'] for v in out[key]['outputs'].values())):raise ValueError('duplicate forecast origin')
                out[key]=r
    return out
def forecasts(receipts,source,start,end):
    mins=list(range(((start+59999)//60000)*60000,end,60000));post=set(mins[30:])
    metrics={}
    for policy in ('S','E','F3','F5','F10'):
        full=[];timely=[];admission=[];alllags=[];individual=Counter();carry=0;over=0
        for t in mins:
            r=receipts.get((source,t))
            if not r:continue
            v=r['outputs'][policy];carry+=bool(v['carried']);over+=bool(v['beyond_execution_freshness']);p=v['predictions']
            individual.update(p.keys())
            if len(p)==5:
                full.append(t);lag=(v['finish_ns']-t*10**6)/1e6;alllags.append(lag)
                if 0<=lag<100:
                    timely.append(t)
                    if r['execution_source_ok'] and r['book_ref'] and v['finish_ns']//10**6-r['book_ref'][1]<=2000:admission.append(t)
        missing=sorted(post-set(timely))
        metrics[policy]=dict(scheduled=len(mins),post_warmup=len(post),full=len(full),individual=dict(individual),timely=len(timely),
           timely_post=len(post&set(timely)),timely_post_pct=percent(len(post&set(timely)),len(post)),fresh_execution_ceiling=len(admission),
           carried_endpoints=carry,over_two_seconds=over,latency_ms=stats(alllags),missed_post_intervals=runs(missing,MIN))
    return metrics
def differences(receipts,src,other):
    stats_by={}
    for p1,p2 in [('S','E'),('E','F3'),('E','F5'),('E','F10'),('F5','F10'),('F10','F10'),('E','E')]:
        common=[];calls=Counter();d=defaultdict(list);h=[]
        for (s,t),r in receipts.items():
            if s!=src or (other,t) not in receipts:continue
            a=r['outputs'][p1];b=receipts[other,t]['outputs'][p2]
            if len(a['predictions'])!=5 or len(b['predictions'])!=5:continue
            common.append(t);h.append(sum(abs(x-y) for x,y in zip(a['state'],b['state'])))
            for k,pa in a['predictions'].items():
                pb=b['predictions'][k];calls[k]+=pa['call']!=pb['call'];d['direction'].append(abs(pa['direction']-pb['direction']))
                d['breakout'].append(abs(pa['breakout']-pb['breakout']))
                if k=='FIX':
                    for x,y in zip(pa['experts'],pb['experts']):d['expert'].append(abs(x-y))
        stats_by[p1+'-'+p2]=dict(common=len(common),call_disagreements=dict(calls),abs_delta={k:stats(v) for k,v in d.items()},hmm_l1=stats(h))
    return stats_by
def system_measurement(k,frame):
    samples=[json.loads(line) for line in (PRIVATE/'observe.jsonl').read_text().splitlines()]
    names=parts(k)
    groups=defaultdict(list)
    for r in samples:
        for name in names:
            if name in r['resources']:
                v=r['resources'][name];groups[name,v['pid'],v['start']].append((r['at'],v))
    duration=cpu=network=writes=0;peak=0;tcp_duration=0
    for group in groups.values():
        for t,v in group:peak=max(peak,v['rss'])
        for (ato,a),(bto,b) in zip(group,group[1:]):
            duration+=(bto-ato)/1000;cpu+=b['cpu']-a['cpu'];writes+=b['write_bytes']-a['write_bytes']
            if 'socket' in a and a.get('socket')==b.get('socket') and b['tcp_received']>=a['tcp_received']:
                network+=b['tcp_received']-a['tcp_received'];tcp_duration+=(bto-ato)/1000
    result=dict(sampled_process_seconds=duration,sampled_cpu_seconds=cpu,sampled_rss_max_bytes=peak,sampled_storage_io_bytes=writes,
            tcp_matched_seconds=tcp_duration,tcp_rx_lower_bound_bytes=network)
    if k!='A':
        docs=[json.loads((PRIVATE/(n+'.end')).read_bytes()) for n in names if (PRIVATE/(n+'.end')).exists()]
        result.update(end_receipts=len(docs),process_cpu_seconds=sum(v['cpu'] for v in docs),rss_peak_kib=max((v['rss'] for v in docs),default=0),
                      evidence_bytes=sum(f.stat().st_size for n in names for f in PRIVATE.glob(n+'.*')))
    else:result['production_frame_payload_bytes']=sum(len(json.dumps(v[3],separators=(',',':')).encode()) for v in frame.values() if v[3])
    return result
def rest(channels):
    series=[r for r in map(json.loads,(PRIVATE/'observe.jsonl').read_text().splitlines()) if 'rest' in r]
    index={k:{i:s for (i,t),s in ids.items()} for k,ids in channels.items()}
    out={}
    for k,ids in index.items():
        matches=equal=0
        for r in series:
            b=r['rest'];i=b.get('id');sig=tuple(Decimal(v) for v in [*b['bids'][0],*b['asks'][0]])
            if i in ids:matches+=1;equal+=ids[i]==sig
        out[k]=dict(exact_rest_ids=matches,l1_equal=equal)
    pairs=[]
    for line in (PRIVATE/'rest-pairs.jsonl').read_text().splitlines():
        a,b=json.loads(line)
        if 'id' in a[2] and 'id' in b[2]:pairs.append((a,b))
    return dict(samples=len(series),rest_response_ms=stats([r['rest_received']-r['at'] for r in series]),
                server_current_minus_update_ms=stats([r['rest']['current']-r['rest']['update'] for r in series]),
                by_source=out,pair_count=len(pairs),pairs_unchanged_id=sum(a[2]['id']==b[2]['id'] for a,b in pairs),
                pairs_unchanged_top=sum((a[2]['bids'][0],a[2]['asks'][0])==(b[2]['bids'][0],b[2]['asks'][0]) for a,b in pairs))
def measure(partial=False):
    plan=json.loads((PRIVATE/'window.json').read_bytes());start=plan['start'];end=min(plan['end'],time.time_ns()//100000000*100) if partial else plan['end']
    if not partial and time.time_ns()//10**6<end:raise ValueError('trial still running')
    receipts=load_predictions();allids={};details={};rr={}
    for k in 'ABCD':
        frame=load_frames(k,start,end);g=grid(frame,start,end)
        if k=='A':
            rec,ids=tape(frame);wire=dict(basis='distinct committed books; pre-filter counts unobserved',**intervals(rec))
            counter=defaultdict(list)
            for _,gen,_,_,a,r in frame.values():counter[gen].append((a,r))
            with closing(ro(production_tape())) as db:
                prior=db.execute('select stream,accepted,reconnects from frame where t<? order by t desc limit 1',(start,)).fetchone()
            wire['accepted_counter_delta']=sum(v[-1][0]-(prior[1] if prior and gen==prior[0] else 0) for gen,v in counter.items())
            wire['reconnect_counter_delta']=sum(v[-1][1]-(prior[2] if prior and gen==prior[0] else 0) for gen,v in counter.items())
        else:wire,rec,ids=by_wire(k,frame)
        allids[k]=ids;rr[k]=rec
        details[k]=dict(grid=g,wire=wire,periodicity=spectrum(rec,start,end),resources=system_measurement(k,frame),
                  forecasts=forecasts(receipts,k,start,end),policy_differences=differences(receipts,k,k))
    pairs={}
    for i,k in enumerate('ABCD'):
        for j in 'ABCD'[i+1:]:
            a,b=allids[k],allids[j];common=a.keys()&b.keys()
            pairs[k+j]=dict(common_ids_and_times=len(common),same_l1=sum(a[x]==b[x] for x in common),
                only_first=len(a.keys()-common),only_second=len(b.keys()-common),forecasts=differences(receipts,k,j))
    return dict(start=start,end=end,partial=partial,sources=details,join=pairs,rest=rest(allids))
if __name__=='__main__':
    partial='--partial' in sys.argv
    out=PRIVATE/('interim-metrics.json' if partial else 'metrics.json')
    out.write_text(json.dumps(measure(partial),indent=2,default=lambda n:n.item()))
