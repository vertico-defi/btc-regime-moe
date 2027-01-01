"""Read-only prospective reporting on committed records only."""
import json,shutil,sqlite3,sys,time,zlib
from contextlib import closing
from datetime import datetime,timezone
from decimal import Decimal
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PROJECT=ROOT.parents[2]
def utc(ms):return datetime.fromtimestamp(ms/1000,timezone.utc).isoformat(timespec='milliseconds')
def view(path):
    db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=1)
    db.execute('pragma query_only=ON');db.execute('begin')
    return db
def report(current_policy=False):
    prior=json.loads((ROOT/'boundary.json').read_bytes())['cut']
    prod=PROJECT/'experiments/gate_moe_forward_five/production'
    folder=prod/json.loads((prod/'generation.json').read_bytes())['folder']
    if folder.resolve()!=folder or folder.parent!=prod:raise ValueError('invalid enrolled generation')
    with closing(view(folder/'paper.sqlite3')) as db:
        db.row_factory=sqlite3.Row
        sess=db.execute('select * from sessions order by rowid desc limit 1').fetchone()
        version=db.execute('select version from continuity_sessions where session=?',(sess['id'],)).fetchone()[0]
        first=db.execute('select min(s.first_slot) from sessions s join continuity_sessions v on v.session=s.id where (? is null or v.version=?)',
                         (version if current_policy else None,version)).fetchone()[0]
        if first is None:raise ValueError('no amended writer commitment')
        t,x,recv,bid,ask=db.execute('select t,exchange_ms,receive_ms,bid,ask from ticks order by t desc limit 1').fetchone()
        cp=json.loads(zlib.decompress(db.execute("select v from meta where k='checkpoint'").fetchone()[0]))
        if t!=cp['timestamp_ms'] or cp['cohort_index']!=prior['cohort'] or cp['faulted']:raise ValueError('checkpoint or enrollment mismatch')
        count=(t-first)//100+1
        raw,observed,newly_received=db.execute('select count(*),count(bid),coalesce(sum(receive_ms>t-100),0) from ticks where t between ? and ?',(first,t)).fetchone()
        extra=dict(db.execute('select kind,count(*) from continuity_slots where t between ? and ? group by kind',(first,t)))
        observed+=extra.get('observed',0);carried=extra.get('carried',0)
        newly_received+=db.execute("select count(*) from continuity_slots where kind='observed' and t between ? and ? and receive_ms>t-100",(first,t)).fetchone()[0]
        lower=max(sess['first_slot'],t-1_800_000)
        valid=set(v[0] for v in db.execute('select t from ticks where t between ? and ? and bid is not null',(lower,t)))
        valid.update(v[0] for v in db.execute('select t from continuity_slots where session=? and t between ? and ?',(sess['id'],lower,t)))
        omissions=0
        if db.execute("select 1 from sqlite_master where name='continuity_omissions'").fetchone():
            omissions=db.execute('select count(*) from continuity_omissions where t between ? and ?',(first,t)).fetchone()[0]
            valid.update(v[0] for v in db.execute('select t from continuity_omissions where session=? and t between ? and ?',(sess['id'],lower,t)))
        streak=next(((t-slot)//100 for slot in range(t,lower-1,-100) if slot not in valid),(t-lower)//100+1)
        scheduled=t//60000-(first+59999)//60000+1
        scheduled=max(0,scheduled)
        eligible_start=((first+1800000+59999)//60000)*60000
        nominal=max(0,(t-eligible_start)//60000+1)
        batches=[];timely=after=admitted=strict=0
        for ts,b in db.execute('select t,payload from decisions where t>=? order by t',(first,)):
            a=json.loads(zlib.decompress(b))
            if a['timestamp_ms']!=ts or set(a['predictions'])!=set(prior['cohort']['five']['roster']) or a['enrolled']:raise ValueError('bad five-policy record')
            lag=a['finished_ms']-ts;ok=0<=lag<100
            timely+=ok;after+=ok and ts>=eligible_start;admitted+=bool(a['risk_allowed'] and a['on_time']);strict+=bool(a.get('original_strict_eligible'))
            batches.append(dict(t=ts,utc=utc(ts),latency_ms=lag,timely=ok,admission=a['risk_allowed'],strict=a.get('original_strict_eligible'),calls={k:v['call'] for k,v in a['predictions'].items()}))
        last3=batches[-3:]
        consecutive=len(last3)==3 and all(a['timely'] and a['t']>=sess['first_slot'] for a in last3) and last3[1]['t']-last3[0]['t']==last3[2]['t']-last3[1]['t']==60000
        balances={}
        mid=None if bid is None or ask is None else float((Decimal(bid)+Decimal(ask))/2)
        for key,account in cp['accounts'].items():
            summary={n:account[n] for n in ('cash','position','pending_side','pending_reason','trades','turnover')}
            summary['equity_at_committed_quote']=(account['cash'] if not account['position'] else
                None if mid is None else account['cash']+account['qty']*(mid-account['entry']))
            balances[json.loads(key)[1]]=summary
    with closing(view(ROOT/'state/capture.sqlite3')) as db:
        lo,hi,captured,valid=db.execute('select min(t),max(t),count(*),count(quote) from frame').fetchone()
        latest=db.execute('select t,quote,stream from frame order by t desc limit 1').fetchone()
        generations=db.execute('select count(distinct stream) from frame').fetchone()[0]
        durable_bytes=db.execute('pragma page_count').fetchone()[0]*db.execute('pragma page_size').fetchone()[0]
    capture_store=sum(p.stat().st_size for p in (ROOT/'state').glob('capture.sqlite3*') if p.exists())
    now=time.time_ns()//1000000;den=(hi-lo)//100+1
    # Include every elapsed minute whose 100 ms decision deadline has passed.
    due=max(0,(now-100)//60000-(first+59999)//60000+1)
    due_post=max(0,(now-100-eligible_start)//60000+1)
    return dict(utc=utc(now),version=version,first_slot=first,first_slot_utc=utc(first),session=sess['id'],closed=sess['ended_ms'] is not None,slot=t,exchange=x,
                journal_age_ms=now-t,quote_age_ms=None if x is None else now-x,receive_age_ms=None if recv is None else now-recv,enrollment=cp['cohort_index'],
                accounts=balances,coverage=dict(scheduled=count,observed=observed,carried=carried,missing=count-observed-carried,
                raw_tick_rows=raw,recorder_only_observed=extra.get('observed',0),received_during_slot=newly_received,
                sampled_existing_book=observed-newly_received,valid_streak=streak,isolated_omissions=omissions,uncommitted_elapsed_slots=max(0,(now-100-t)//100)),decisions=dict(scheduled=scheduled,elapsed_deadlines=due,elapsed_post_warmup=due_post,completed=len(batches),timely=timely,
                nominal_post_warmup=nominal,timely_post_warmup=after,admission_allowed=admitted,strict_eligible_decisions=strict,last_three=last3,
                consecutive_timely=consecutive),recorder=dict(first=lo,latest=hi,age_ms=now-hi,generations=generations,scheduled=den,committed=captured,
                observed=valid,missing=den-valid,latest_quote_age_ms=now-json.loads(latest[1])['exchange_ms'] if latest[1] else None,
                durable_database_bytes=durable_bytes,store_bytes=capture_store,cap_bytes=2*1024**3,
                filesystem_free_bytes=shutil.disk_usage(ROOT).free,recorder_floor_bytes=33854097518+32*1024**2))
if __name__=='__main__':print(json.dumps(report(),sort_keys=True))
