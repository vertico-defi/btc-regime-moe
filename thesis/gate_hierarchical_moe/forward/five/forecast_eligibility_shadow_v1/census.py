"""Private per-minute census and public grouped accounting, using the authenticated production sample."""
from pathlib import Path
import csv,datetime as dt,itertools,json,math,sqlite3,sys,zlib
from collections import Counter
from contextlib import closing
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,BASE,ROOT,PRIOR,require,write_new
sys.path.insert(0,str(PRIOR))
from storage import g,sample
from storage_review import nearest_previous
def utc(t):return dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).isoformat(timespec='milliseconds')
def assess():
    prod=json.loads(sorted((PRIOR/'private').glob('production-*.json'))[-1].read_bytes())
    start,end=prod['start'],prod['end']
    stamps=list(range((start//60000+1)*60000,end+1,60000))
    with closing(sqlite3.connect((g/'paper.sqlite3').as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('pragma query_only=ON');db.execute('begin')
        decisions={t:json.loads(zlib.decompress(b)) for t,b in db.execute('select t,payload from decisions where t>? and t<=?',(start,end))}
    invalid={t for lo,hi,_ in prod['invalid']+prod['omissions'] for t in range(lo,hi+1,100)}
    rows=[];stages=Counter()
    for t in stamps:
        s=next((x for x in prod['sessions'] if x[0]<=t<=(x[1] or end)),None)
        a=decisions.get(t)
        if a:
            n=len(a['predictions']);delay=a['finished_ms']-t;ok=0<=delay<100 and n==5;admit=a['risk_allowed']
            stage='timely_permitted' if ok and admit else 'timely_veto' if ok else 'late_or_partial'
            cause='swapping_guard_draining' if stage=='timely_veto' else stage
        else:
            n=0;delay=None;admit=None
            if s is None:stage='between_writers';cause=stage
            elif t-s[0]<1800000:stage='initial_warmup';cause='cold_start' if s==prod['sessions'][0] else 'restart_warmup'
            elif any(t-1800000<=bad<=t for bad in invalid):stage='broken_lookback';cause='invalid_or_missing_quote_in_lookback'
            else:stage=cause='eligible_without_batch'
        stages[stage]+=1;rows.append((t,cause,n,delay,admit))
    require(stages==Counter(prod['classified']) and len(stamps)==prod['scheduled'],'authenticated disposition mismatch')
    p=HERE/'private'/f'production-minutes-{end}.csv'
    if not p.exists():
        with p.open('x') as out:
            w=csv.writer(out);w.writerow(['scheduled_utc','disposition','policies','finish_delay_ms','risk_permitted'])
            w.writerows((utc(t),*rest) for t,*rest in rows)
    runs=[]
    for reason,group in itertools.groupby(rows,key=lambda x:x[1]):
        group=list(group);runs.append(dict(reason=reason,first=utc(group[0][0]),last=utc(group[-1][0]),minutes=len(group)))
    earn=stages['timely_permitted']+stages['timely_veto']
    out=dict(deployment=utc(start),asof=utc(end),scheduled=len(stamps),timely=earn,availability=earn/len(stamps),stages=stages,ranges=runs,
        production_identities=dict(supervisor=prod['parent'],worker=prod['worker'],receiver=prod['receiver']['pid']),
        sessions=[dict(first=utc(f),last=utc(l) if l else None,clean=bool(c) if l else None) for f,l,_,c in prod['sessions']],
        invalid_slots=[(utc(a),utc(b),n) for a,b,n in prod['invalid']],unrecorded_within_session=prod['omissions'],
        recovery_timer_completions=prod['timer_completions'],feed=[(utc(x['utc_ms']),x['event'],x.get('error_type')) for x in prod['feed']],
        receipt_disposition=prod['receipt_audit'],drains=[dict(utc=utc(x['utc_ms']),predicate=x['predicate'],delta=x['delta_bytes'],available_kib=x['available_kib'],memory_psi=x['memory_psi'],io_psi=x['io_psi']) for x in prod['receipts'] if x['actor']=='parent'],
        last_timely=utc(max(t for t,_,n,d,_ in rows if n==5 and 0<=d<100)),quote_age_ms=prod['host']['frames'][-1]['age_ms'])
    return out,prod
def inventory(prod):
    from storage import allocated
    group=BASE/'group2_recovery_20261231'
    log=max((group/'private').glob('cleanup-*.jsonl'))
    evs=[json.loads(i) for i in log.read_bytes().splitlines()]
    before=evs[0]['free'];after=evs[-1]['free'];ops=[r for r in evs if r['event']=='removed']
    proof={r['month']:r for r in evs if r['event']=='verified'}
    require(len(ops)==len(proof)==36 and evs[-1]['event']=='end','cleanup verification')
    for r in ops:
        v=proof[r['month']];require(not (ROOT/'experiments/gate_exit_moe/cache'/(r['month']+'.trades')).exists(),'cache still exists')
        for path,stat,checksum in v['days']:
            p=Path(path);s=p.stat();require(s.st_ino==stat[1] and s.st_size==stat[2] and s.st_mtime_ns==stat[3],'retained daily mutation')
        for path,stat in v['dependencies'].items():
            s=Path(path).stat();require(s.st_ino==stat[1] and s.st_size==stat[2] and s.st_mtime_ns==stat[3],'retained dependency mutation')
    released=sum(r['allocated'] for r in ops)
    now=sample();remaining=now['free_bytes']-prod['required']
    with (g/'operational_health.jsonl').open('rb') as f:
        last=nearest_previous(f,now['utc_ns']//10**6);day=nearest_previous(f,last['utc_ms']-86400000)
        pre=nearest_previous(f,evs[0]['utc_ns']//10**6-1000);pre_day=nearest_previous(f,pre['utc_ms']-86400000)
    def rate(a,b,add=0):return (a['sample']['free_bytes']-b['sample']['free_bytes']+add)*86400000/(b['utc_ms']-a['utc_ms'])
    trend=rate(day,last,released);prior=rate(pre_day,pre)
    growth=(prod['journal_main_growth']+prod['health_log_growth_bytes'])*86400000/(prod['end']-prod['start'])
    return dict(n=len(ops),retained_days=sum(len(x['days']) for x in proof.values()),allocated_removed=released,measured_net=after-before,free_at_start=before,free_at_end=after,
                asof=utc(now['utc_ns']//10**6),available=now['free_bytes'],required=prod['required'],headroom=remaining,
                precleanup_fs_rate=prior,precleanup_fs_runway_days=remaining/prior if prior>0 else None,
                gross_fs_rate_adjusted_for_known_reclaim=trend,adjusted_fs_runway_days=remaining/trend if trend>0 else None,
                production_journal_health_rate=growth,production_only_runway_days=remaining/growth)
if __name__=='__main__':
    out,prod=assess();storage=inventory(prod);print(json.dumps(dict(production=out,storage=storage),indent=2))
