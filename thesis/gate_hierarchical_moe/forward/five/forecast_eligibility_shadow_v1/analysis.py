"""Reconcile the strict WAL and isolated scorer, with one result per scheduled origin and policy."""
from collections import Counter,deque
import contextlib
from contextlib import closing
from decimal import Decimal
from itertools import groupby
import copy,csv,hashlib,json,math,os,sqlite3,sys,tempfile,time,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,BASE,PRIOR,MIB,ROSTER,encoded,models,ordinary,paths,require,write_new
from compact import EvidenceFolder,records
paths()
import arm
def rows(folder,name,prefix=False):
    with (folder/(name+'.elz')).open('rb') as f:
        yield from (json.loads(x) for x in records(f,prefix))
def db_path(folder):return folder/'fixture/tmp/synthetic/shadow/paper.sqlite3'
def ro(path):
    wal=Path(str(path)+'-wal')
    if wal.exists() and wal.stat().st_size:
        require(Path(str(path)+'-shm').is_file(),'missing WAL index: retain evidence for isolated forensic copy')
        flags='mode=ro'
    else:flags='mode=ro&immutable=1'
    con=sqlite3.connect(path.resolve().as_uri()+'?'+flags,uri=True);con.execute('pragma query_only=ON');con.execute('begin')
    return con
def full(folder):
    import numpy as np
    from compare import minimal_replay,clocks,identical
    import shadow_audit
    from reconcile import unpack
    model=models();meta=json.loads((folder/'run.json').read_bytes());start=meta['start'];end=start+meta['count']*100
    strict_audit=shadow_audit.audit(EvidenceFolder(folder),model,meta)
    require(strict_audit['committed']==meta['count'] and strict_audit['overflow']==0,'strict continuity')
    model.hmm.q=model.hmm.t=None
    own=json.loads((folder/'ownership.json').read_bytes());gen=meta['generation']
    require(gen==own['generation'],'ownership')
    with closing(ro(db_path(folder))) as db:
        require(db.execute('select id,clean from sessions').fetchall()==[(own['session'],1)],'writer session fence')
        acts={t:unpack(v) for t,v in db.execute('select t,payload from decisions order by t')}
        ticks={t:(cap,ex,rx,uid,b,bs,a,az) for t,cap,ex,rx,uid,b,bs,a,az in db.execute('select t,at_ns,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size from ticks join captures using(t) where t%60000=0')}
    routes={};seen=set()
    for g,session,t,cap,slo,shi,enq,upper,ok in rows(folder,'routes'):
        require(g==gen and session==own['session'] and t not in routes and cap==ticks[t][0] and cap<=slo<=shi<=enq<=upper,'endpoint route')
        routes[t]=(enq,ok)
    comp={}
    for t,began,finish,screened in rows(folder,'strict-time'):
        require(t not in comp and t in acts and routes[t] and ticks[t][0]<=began<=finish<=screened and screened//10**6==acts[t]['finished_ms'],'strict compute timing')
        comp[t]=(began,finish)
    require(set(comp)==set(acts),'missing strict compute timing')
    raw={}
    for v in rows(folder,'forecasts'):
        t=v['origin'];require(t not in raw and v['session']==own['session'] and routes[t]==(v['enqueued'],True) and v['cap']==ticks[t][0],'forecast identity')
        require(v['began']<=v['finish'] and (meta['mode']=='accelerated' or v['cap']<=v['enqueued']<=v['began']),'forecast chronology')
        raw[t]=v
    times=list(range(((start+59999)//60000)*60000,end,60000))
    require(set(routes)==set(times) and set(raw)=={t for t,(_,ok) in routes.items() if ok},'missing or duplicated endpoint')
    endpoints={}
    for t in raw:
        cap,ex,rx,uid,b,bs,a,az=ticks[t]
        if uid is None:endpoints[t]=(None,None,gen)
        else:
            require(ex<=rx<=t and t-ex<=2000,'stale endpoint')
            endpoints[t]=(float((Decimal(b)+Decimal(a))/2),tuple(map(float,(b,bs,a,az))),gen)
    mids,joint,_,flags=clocks(times,endpoints,True)
    oracle=minimal_replay(times,endpoints,mids,joint,model)
    paired=Counter();post=Counter();parity=Counter();missing=Counter();reasons=Counter()
    eligible_pair=Counter();clock_runs={'S':[],'E':[]};latencies={'S':[],'E':[]}
    def bucket(a,b):return 'both' if a and b else 'S_only' if a else 'E_only' if b else 'neither'
    # Separate analysis tables have no production or shadow-accounting connection.
    dest=folder/'origin-results.sqlite3';existing=dest.exists()
    with contextlib.ExitStack() as stack:
        if existing:output=stack.enter_context(closing(ro(dest)))
        else:
            scratch=Path(stack.enter_context(tempfile.TemporaryDirectory(dir=folder)))/'results.sqlite3'
            output=stack.enter_context(closing(sqlite3.connect(scratch)))
            output.execute('pragma max_page_count=6144')
            output.execute('pragma journal_mode=memory')
            output.execute('begin immediate')
            output.execute('create table forecasts(stream text,session text,t integer,branch text,policy text,eligible integer,timely integer,risk_permitted integer,reason text,record blob,primary key(stream,session,t,branch,policy)) without rowid')
        for t in times:
            s=acts.get(t);e=raw.get(t,{});pred=e.get('predictions',{})
            expected=oracle.get(t)
            require(bool(pred)==bool(expected),'unexpected model eligibility')
            if expected:require(identical(pred,expected[0]) and identical(e['state'],expected[1]) and e['reset']==expected[2],'E independent replay mismatch')
            st=bool(s and len(s['predictions'])==5 and 0<=s['finished_ms']-t<100)
            et=bool(len(pred)==5 and t*10**6<=e['finish']<(t+100)*10**6)
            eligible_pair[bucket(bool(s),len(pred)==5)]+=1
            paired[bucket(st,et)]+=1
            if t>=start+1800000:post[bucket(st,et)]+=1
            for k,ok in (('S',st),('E',et)):clock_runs[k].append(ok)
            if s:latencies['S'].append(s['finished_ms']-t)
            if e and pred and meta['mode']!='accelerated':latencies['E'].append(e['finish']/1e6-t)
            if s and len(pred)==5:
                parity['common']+=1
                require(identical(e['features'],s['features']) and all(identical(pred[k],s['predictions'][k]) for k in ROSTER[:-1]),'stateless or input mismatch')
                sprior=model.hmm.pi if s['state_reset'] else np.asarray(acts[t-60000]['state'])@model.hmm.transition
                equal=np.array_equal(sprior,e['prior'])
                parity['natural_equal_prior']+=int(equal)
                if equal:require(identical(e['state'],s['state']) and identical(pred,s['predictions']),'identical prior mismatch')
                # Only a discarded audit copy takes a controlled prior. Progressing states stay independent.
                audit_model=copy.copy(model);audit_model.hmm=copy.deepcopy(model.hmm)
                audit_model.hmm.t=None if s['state_reset'] else t-60000
                audit_model.hmm.q=None if s['state_reset'] else np.asarray(acts[t-60000]['state'])
                test=audit_model.infer({k:(np.asarray(v) if isinstance(v,list) else v) for k,v in e['features'].items()})
                require(identical(test['state'],s['state']) and identical(test['predictions'],s['predictions']),'controlled prior mismatch')
                parity['controlled_prior_exact']+=1
                parity['natural_REG_differences']+=int(not identical(pred['REG'],s['predictions']['REG']))
                parity['call_differences']+=int(any(pred[k]['call']!=s['predictions'][k]['call'] for k in pred))
            for branch,available,is_timely,risk in [('S',s['predictions'] if s else {},st,int(s['risk_allowed']) if s else None),('E',pred,bool(e and t*10**6<=e['finish']<(t+100)*10**6),None)]:
                for k in ROSTER:
                    value=available.get(k)
                    if value is not None:reason='forecast'
                    elif branch=='S':reason='strict_lookback'
                    elif t not in raw:reason='endpoint_queue_drop'
                    else:reason='price_window' if not e['price_window'] else 'REG_L1'
                    if value is None:missing[branch+'_'+k]+=1
                    reasons[branch+'_'+reason]+=1
                    values=(gen,own['session'],t,branch,k,int(value is not None),int(value is not None and is_timely),risk,reason,zlib.compress(encoded(value)) if value is not None else None)
                    if existing:
                        actual=output.execute('select * from forecasts where stream=? and session=? and t=? and branch=? and policy=?',values[:5]).fetchone()
                        require(actual==values,'prior derived ledger differs')
                    else:output.execute('insert into forecasts values(?,?,?,?,?,?,?,?,?,?)',values)
        if not existing:output.commit()
        require(output.execute('pragma integrity_check').fetchone()==('ok',) and output.execute('select count(*) from forecasts').fetchone()[0]==10*len(times),'origin ledger')
        if not existing:
            os.link(scratch,dest)
            fd=os.open(folder,os.O_DIRECTORY)
            try:os.fsync(fd)
            finally:os.close(fd)
    longest={k:max((sum(1 for _ in group) for ok,group in groupby(v) if not ok),default=0) for k,v in clock_runs.items()}
    result=dict(mode=meta['mode'],scheduled=len(times),post_warmup=sum(post.values()),paired_eligible=eligible_pair,paired_timely=paired,post_timely=post,
                strict_audit=strict_audit,parity=parity,missing_per_policy=missing,reason_policy_counts=reasons,
                E_queue_drops=len(times)-len(raw),S_resets=sum(bool(a['state_reset']) for a in acts.values()),
                E_resets=sum(bool(a.get('reset')) for a in raw.values()),longest_timely_miss=longest,
                latency_ms={k:dict(n=len(v),p99=sorted(v)[math.ceil(.99*len(v))-1] if v else None,maximum=max(v,default=None)) for k,v in latencies.items()})
    report=folder/'analysis.json'
    if report.exists():require(encoded(json.loads(report.read_bytes()))==encoded(result),'previous audit differs')
    else:write_new(report,result)
    return result
def prefix(folder):
    """Recover a verified common durable prefix without appending to any scientific record."""
    model=models()
    from features import Clock
    from account import Account
    from cohort_journal import account_id
    from reconcile import unpack,same
    meta=json.loads((folder/'run.json').read_bytes());start=meta['start']
    clock=Clock(*model.reference.head[42][:2]);accounts={k:Account() for k in ROSTER}
    inp=iter(rows(folder,'input',True));tim=iter(rows(folder,'timings',True));of=iter(rows(folder,'offers',True))
    pending=deque();book=None;seen=n=decisions=events=0
    with closing(ro(db_path(folder))) as db:
        require(db.execute('pragma integrity_check').fetchone()==('ok',),'journal integrity')
        durable=db.execute('select count(*) from captures').fetchone()[0]
        actions={t:unpack(v) for t,v in db.execute('select t,payload from decisions')}
        econ={}
        for t,v in db.execute('select t,payload from events order by t,account,ordinal'):econ.setdefault(t,[]).append(unpack(v))
        for seq,t,cap,digest in db.execute('select seq,t,at_ns,digest from captures order by seq'):
            offer=next(of,None);trace=next(tim,None)
            if offer is None or trace is None:break
            require(offer[:3]==[seq,cap,True] and trace[:2]==[seq,cap] and t==start+n*100 and seq==n,'prefix sequence')
            while seen<offer[4]:
                row=next(inp,None)
                if row is None:break
                j,kind,rx,observed,b=row;require(j==seen and observed<=cap,'prefix source chronology');seen+=1
                if kind=='invalidate':book=None;pending.clear()
                else:pending.append(b)
            if seen<offer[4]:break
            while pending and pending[0]['receive_ms']<=t:book=pending.popleft()
            quote=book if book and t-book['exchange_ms']<=2000 else None
            require(hashlib.sha256(encoded([meta['generation'],seq,t,cap,quote])).hexdigest()==digest,'prefix frame digest')
            features=clock.tick(t,quote);action=actions.get(t)
            require(bool(features)==bool(action),'prefix clock mismatch')
            if action:
                prediction=model.infer(features)
                require(all(same(prediction[k],action[k]) for k in ('predictions','state','state_reset')),'prefix forecast mismatch')
                decisions+=1
            expected=[]
            for idx,k in enumerate(ROSTER):
                valid=t*10**6<=trace[6][idx]<(t+100)*10**6;acc=accounts[k];extra=[]
                if valid and not trace[8] and acc.pending_side:acc._missing(t,extra)
                call=action['predictions'][k]['call'] if action and action['on_time'] and valid and trace[8] else None
                for ev in extra+acc.step(t,quote['mid'] if valid and quote else None,call):
                    expected.append(dict(**ev,cohort='five',policy=k,account=account_id('five',k)))
            require(sorted(expected,key=lambda x:x['account'])==econ.get(t,[]),'prefix economic mismatch')
            n+=1;events+=len(expected)
    # A missing/torn forecast chunk only reduces the provable E prefix. Never reissue a forecast.
    ef=list(rows(folder,'forecasts',True));ep=models();from endpoint import Endpoint
    calc=Endpoint(ep);ef_count=0
    with closing(ro(db_path(folder))) as db:
        for x in ef:
            t=x['origin']
            if t>=start+n*100:break
            rec=db.execute('select exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size from ticks where t=?',(t,)).fetchone()
            ex,rx,uid,b,bs,a,az=rec
            quote=None if uid is None else dict(exchange_ms=ex,receive_ms=rx,id=int(uid),bid=b,bid_size=bs,ask=a,ask_size=az,mid=str((Decimal(b)+Decimal(a))/2))
            y=calc.step(json.loads((folder/'ownership.json').read_bytes())['session'],t,x['cap'],quote)
            require(all(encoded(y[k])==encoded(x[k]) for k in y),'prefix E state mismatch')
            ef_count+=1
    # Source/timing evidence can lag WAL at an abrupt kill. Check the entire durable
    # state separately without assigning timing or source provenance to that suffix.
    from decimal import Decimal as Price
    sys.path.insert(0,str(PRIOR/'private/public-review'))
    from review_trial import verify_fill_ledger
    frozen=models();fc=Clock(*frozen.reference.head[42][:2]);durable_forecasts=0
    with closing(ro(db_path(folder))) as db:
        checkpoint=unpack(db.execute("select v from meta where k='checkpoint'").fetchone()[0])
        ledgers=verify_fill_ledger(db,ROSTER,checkpoint,account_id)
        for t,ex,rx,uid,b,bs,a,az in db.execute('select t,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size from ticks order by t'):
            quote=None if uid is None else dict(exchange_ms=ex,receive_ms=rx,id=int(uid),bid=b,bid_size=bs,ask=a,ask_size=az,mid=str((Price(b)+Price(a))/2))
            row=fc.tick(t,quote);record=actions.get(t)
            require(bool(row)==bool(record),'durable eligibility mismatch')
            if record:
                out=frozen.infer(row)
                require(same(row,record['features']) and all(same(out[k],record[k]) for k in ('predictions','heads','economic_heads','state','state_reset')),'durable HMM replay mismatch')
                durable_forecasts+=1
        require(checkpoint['decisions']==durable_forecasts,'durable checkpoint decision count')
    return dict(durable_forecasts_verified=durable_forecasts,durable_fill_ledgers_verified=ledgers,durable_slots=durable,fully_proved_common_slots=n,unproved_durable_suffix=durable-n,strict_decisions=decisions,events=events,E_rows=ef_count,complete=False)
if __name__=='__main__':
    folder=Path(sys.argv[2]).resolve()
    if sys.argv[1]=='prefix':
        result=prefix(folder);write_new(HERE/'private'/f'prefix-review-{time.time_ns()}.json',result)
    else:result=full(folder)
    print(json.dumps(result))
