"""Private, read-only post-cutover census using the authenticated journal and deployment evidence."""
from pathlib import Path
from contextlib import closing
from collections import Counter
import json,os,subprocess,sys,time,zlib
out=Path(__file__).resolve().parent
base=out.parent
deployment=base/'diagnostics_deployment_20261231T102656Z'
sys.path[:0]=[str(deployment),str(base/'dashboard')]
import observe as obs
import vqr_five as dash
s=obs.s
def log(p):return [json.loads(v) for v in p.read_bytes().splitlines() if v]
def series(timestamps,step):
    groups=[]
    for t in timestamps:
        if not groups or groups[-1][-1]+step!=t:groups.append([t])
        else:groups[-1].append(t)
    return [[g[0],g[-1],len(g)] for g in groups]
def main():
    cut=s.read('release-exchanged')['exchange_confirmed_ns']//1000000
    grant,h=s.pp.production()
    a=s.read('accepted')['host']
    assert grant.amendment['proposal_sha256']==s.AUTH_SHA and s.fingerprint(base/'host')==s.ctl.reviewed(s.c)['release']['review_tree']
    assert grant.amendment['previous_checkpoint']==s.read('clean-boundary')['cut']['slot']
    receiver=s.ctl.receiver(s.c)
    assert receiver['invocation']==s.read('receiver-start')['invocation']
    folder=s.DB.parent
    with closing(s.ledger()) as db:
        state=s.prices(db)
        end=state['slot']
        rows=dict(db.execute('select t,(bid is not null and ask is not null and exchange_ms<=receive_ms and receive_ms<=t and t-exchange_ms<=2000) from ticks where t>? and t<=?',(cut,end)))
        sessions=db.execute('select first_slot,final_checkpoint,ended_ms,clean from sessions where first_slot>? order by first_slot',(cut,)).fetchall()
        dec={}
        for t,p in db.execute('select t,payload from decisions where t>? and t<=? order by t',(cut,end)):
            v=dash._action(t,p,end)
            dec[t]=(len(v['predictions']),v['finished_ms']-t,v['risk_allowed'])
        bad=[t for t,ok in rows.items() if not ok]
        book_edges=[]
        for lo,hi,cnt in series(bad,100):
            def edge(sql,ts):
                v=db.execute(sql,(ts,)).fetchone()
                return list(v) if v else None
            before=edge('select t,exchange_ms,receive_ms from ticks where t<? and bid is not null order by t desc limit 1',lo)
            after=edge('select t,exchange_ms,receive_ms from ticks where t>? and bid is not null order by t limit 1',hi)
            book_edges.append(dict(first=lo,last=hi,slots=cnt,preceding=before,following=after))
        assert state['cohort']==s.read('clean-boundary')['cut']['cohort'] and len(state['accounts'])==5
    stamps=range((cut//60000+1)*60000,end+1,60000)
    classified=Counter()
    for t in stamps:
        if t in dec:
            count,delay,risk=dec[t]
            classified[('timely_permitted' if risk else 'timely_veto') if count==5 and 0<=delay<100 else 'late_or_partial']+=1
        else:
            ss=next((x for x in sessions if x[0]<=t<=(x[1] or end)),None)
            if ss is None:k='between_writers'
            elif t-ss[0]<1800000:k='initial_warmup'
            elif not all(rows.get(i) for i in range(t-1800000,t+1,100)):k='broken_lookback'
            else:k='eligible_without_batch'
            classified[k]+=1
    assert sum(classified.values())==len(stamps)
    missing=[];invalid=[]
    for first,last,*_ in sessions:
        for i in range(first,(last or end)+1,100):
            if i not in rows:missing.append(i)
            elif not rows[i]:invalid.append(i)
    health_path=folder/'operational_health.jsonl'
    # Seek directly to the recent suffix and expand only when its first complete sample is newer than cutoff.
    with health_path.open('rb') as f:
        size=f.seek(0,2);length=2**20
        while True:
            off=max(0,size-length);f.seek(off)
            if off:f.readline()
            contents=f.read(size-f.tell()).splitlines(keepends=True)
            data=[(json.loads(l),len(l)) for l in contents if l.endswith(b'\n')]
            if off==0 or data[0][0]['utc_ms']<=cut:break
            length*=2
    sampled=[(r,n) for r,n in data if cut<=r['utc_ms']<=end]
    def resources(rows):
        if not rows:return None
        return dict(n=len(rows),memory_min_kib=min(r['sample']['mem_available_kib'] for r in rows),
            memory_psi_max=[max(r['sample']['memory_psi'][i] for r in rows) for i in (0,1)],
            io_psi_max=[max(r['sample']['io_psi'][i] for r in rows) for i in (0,1)],
            swap_pages=[rows[-1]['sample']['swap_pages'][i]-rows[0]['sample']['swap_pages'][i] for i in (0,1)],
            alerts=dict(Counter(a for r in rows for a in r['alerts']+r['sample']['warnings'])))
    feed=[r for r in log(folder/'feed_events.jsonl') if cut<=r['utc_ms']<=end]
    for r in feed:
        r['nearby_resource_samples']=resources([h for h,_ in sampled if abs(h['utc_ms']-r['utc_ms'])<=3500])
    started=log(folder/'process_events.jsonl')
    current=[r for r in started if cut<=r['utc_ms']<=end]
    assert current[-1]['event']=='start' and current[-1]['pid']==h['worker'] and current[-1]['start_ticks']==h['start_ticks'] and current[-1]['session_id']==h['frames'][-1]['session']
    raw=subprocess.check_output(['journalctl','--user','-u',s.c.UNIT,'-u','gate-five-recovery.service','-u',s.ctl.UNIT,'--since','@'+str(cut//1000),'--no-pager','-o','json'])
    jr=[json.loads(l) for l in raw.splitlines() if l]
    jr=[r for r in jr if cut*1000<=int(r['__REALTIME_TIMESTAMP'])<=end*1000]
    with (out/'private'/f'journal-{end}.jsonl').open('x') as f:
        for r in jr:print(json.dumps(r),file=f)
    logbytes=s.ctl.LOG.read_bytes()
    # Decode the captured prefix without opening the live evidence for append.
    import io,importlib.util
    sys.path.insert(0,str(deployment/'receiver'))
    import receiver as sink
    evidence=sink.Evidence(io.BytesIO(logbytes))
    receipts=list(evidence.uncontested().values())
    result=dict(start=cut,end=end,worker=h['worker'],parent=h['parent'],invocation=h['invocation'],writer_start_ticks=h['start_ticks'],
        same_incarnation=h['invocation']==a['invocation'],receiver=receiver,cohort_count=len(state['accounts']),receipt_audit=evidence.summary(),receipts=receipts,
        resources=resources([r for r,_ in sampled]),health_log_growth_bytes=sum(n for _,n in sampled),journal_main_growth=s.DB.stat().st_size-(deployment/'pre-amendment.sqlite3').stat().st_size,
        notes='main-file growth between closed boundary and present; WAL and SHM measured separately',feed=feed,processes=current,
        sessions=sessions,book_edges=book_edges,classified=classified,scheduled=len(stamps),invalid=series(invalid,100),omissions=series(missing,100),
        first_decision=min(dec,default=None),last_decision=max(dec,default=None),delay_ms=sorted(x[1] for x in dec.values()),
        timer_completions=sum('Finished gate-five-recovery.service' in str(r.get('MESSAGE','')) for r in jr),
        service_messages=[r.get('MESSAGE') for r in jr if 'gate-five-recovery.service' not in str(r.get('MESSAGE',''))],
        host=h,free=h['free_bytes'],required=h['required_bytes'])
    with (out/'private'/f'production-{end}.json').open('x') as f:json.dump(result,f)
    print(json.dumps({k:result[k] for k in ('end','scheduled','classified','invalid','omissions','resources','timer_completions','receipt_audit','journal_main_growth','health_log_growth_bytes')}))
if __name__=='__main__':main()
