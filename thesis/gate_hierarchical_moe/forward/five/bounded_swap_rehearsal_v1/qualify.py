"""Reconcile private disposable results with their unchanged, enrolled synthetic predecessor."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
import zlib

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import rehearsal as r
from release_pair import FILES


def decoded(blob):return json.loads(zlib.decompress(blob))

def inspect(name):
    p=r.fixture.layout(r.BASE/'rehearsals'/name)
    path=p.folder/'paper.sqlite3'
    source=r.seed().folder/'paper.sqlite3'
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('attach ? as prior',(source.as_uri()+'?mode=ro',))
        db.execute('begin')
        r.c.require(db.execute('pragma main.integrity_check').fetchall()==[('ok',)],'fixture journal integrity')
        last=db.execute('select max(t) from prior.ticks').fetchone()[0]
        for table in ('ticks','events','decisions','daily_marks','sessions','cohort_plans'):
            criterion= (' where t<=?' if table in ('ticks','events','decisions','daily_marks') else
                        ' where rowid<=(select max(rowid) from prior.sessions)' if table=='sessions' else '')
            lhs='select * from main.'+table+criterion
            rhs='select * from prior.'+table
            for sql in (lhs+' except '+rhs,rhs+' except '+lhs):
                r.c.require(db.execute(sql,(last,) if '?' in sql else ()).fetchone() is None,'prior '+table+' changed')
        sessions=db.execute('select id,previous_checkpoint,first_slot,final_checkpoint,clean from main.sessions where rowid>(select max(rowid) from prior.sessions) order by rowid').fetchall()
        r.c.require(len(sessions)==2 and sessions[0][1]==last and sessions[1][1]==sessions[0][3] and
                    all(x[-1]==1 and x[1]<x[2]<=x[3] for x in sessions),'invalid rollback chain')
        old=decoded(db.execute("select v from prior.meta where k='checkpoint'").fetchone()[0])
        new=decoded(db.execute("select v from main.meta where k='checkpoint'").fetchone()[0])
        r.c.require(new['cohort_index']==old['cohort_index'] and new['timestamp_ms']==sessions[-1][3] and
                    set(new['accounts'])==set(old['accounts']) and len(new['accounts'])==5,'enrollment differs')
        for k,a in new['accounts'].items():
            r.c.require({x:y for x,y in a.items() if x!='last_ms'}==
                        {x:y for x,y in old['accounts'][k].items() if x!='last_ms'},'synthetic accounting differs')
        discontinuities=db.execute('select count(*) from (select t,lag(t) over(order by t) prev from ticks where t between ? and ?) where t-prev<>100',sessions[0][2:4]).fetchone()[0]
        batches=[]
        for t,b in db.execute('select t,payload from decisions where t between ? and ? order by t',sessions[0][2:4]):
            d=decoded(b)
            r.c.require(set(d['predictions'])=={'VOL','NET','FIX','GATE','REG'},'wrong batch roster')
            batches.append(dict(t=t,ms=d['finished_ms']-t,admitted=d['risk_allowed'],on_time=d['on_time']))
    with closing(sqlite3.connect((p.base/'control/transition.sqlite3').as_uri()+'?mode=ro',uri=True)) as log:
        replies=[json.loads(b) for b, in log.execute("select data from log where label like 'admission:%' order by seq")]
    return dict(fixture=name,sessions=sessions,in_session_omissions=discontinuities,batches=batches,receipts=replies,
                previous_last=last,existing_accounts=5,integrity='ok',rollback_checkpoint=sessions[1][1])


def main(names):
    roles=('bounded','original','bounded_hard','original_hard','same_unit')
    r.c.require(len(names)==len(roles),'supply all five qualified fixture names')
    cases={key:inspect(name) for key,name in zip(roles,names)}
    b=cases['bounded']
    receipts=b['receipts']
    r.c.require([x['state'] for x in receipts[:1]]==['block'] and receipts[-1]['state']=='release' and
                len(receipts)>=4 and all(x['state']=='hold' for x in receipts[1:-1]),'protocol disposition')
    quiet=(receipts[-1]['request']['expires']-receipts[1]['request']['expires'])/1e9
    r.c.require(quiet>=6 and all(q['request']['worker'][2]==b['sessions'][0][0] and q['request']['event']==[[100,10],[108,10]]
                for q in receipts) and len({q['request']['nonce'] for q in receipts})==len(receipts),'unbound receipts')
    real=[a for a in b['batches'] if a['t']>=b['sessions'][0][2]+1800000 and 0<=a['ms']<100]
    r.c.require(len(real)==3 and [a['admitted'] for a in real]==[True,True,False] and
                [a['on_time'] for a in real]==[True,True,False] and
                receipts[0]['slot']<=real[-1]['t']<receipts[-1]['slot'] and
                real[-1]['t']-real[0]['t']==120000 and b['in_session_omissions']==0,'real-time inference or coverage')
    r.c.require(all(not cases[r]['receipts'] for r in roles[1:]),'unexpected tolerance')
    sw=json.loads((r.BASE/'rehearsals'/names[-1]/'switch-verified.json').read_bytes())
    r.c.require(sw['before']!=sw['after'] and sw['checkpoint']==cases['same_unit']['rollback_checkpoint'],'unit rollback')
    readings=[json.loads(f.read_bytes()) for f in (r.BASE/'rehearsals'/names[1]).glob('timings-*.json')]
    timing=max(readings,key=lambda s:s['wake_ms']['n'])
    manifest={n:r.c.sha(HERE/'staged'/n) for n in FILES}
    doc=dict(status='verified',files=manifest,cases=cases,quiet_span_seconds=quiet,
             real_time_batches=real,service_switch=sw,original_timing=timing)
    (HERE/'qualified.json').write_bytes(r.c.canonical(doc))
    print(json.dumps(dict(quiet=quiet,batches=real,original_timing=timing,release=manifest),indent=2))

if __name__=='__main__':main(sys.argv[1:])
