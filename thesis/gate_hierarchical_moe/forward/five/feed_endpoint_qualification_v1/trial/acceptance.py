"""Audit the staged reader, private accounting fixture, public adapters and unchanged production prefix."""
from contextlib import closing
from collections import Counter
import gzip,hashlib,json,sys,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE));import metrics as m

def accounting():
    h=HERE.parent
    handoff=json.loads(next(m.PRIVATE.glob('public-fixture-gate-five-*.json')).read_bytes())
    seed=(h/'amendment/fixture-seed.local').read_text().strip()
    old=h/'rehearsals'/seed/'TradingUni/experiments/gate_moe_forward_five/production/disposable'
    def read(folder):
        with closing(m.ro(folder/'paper.sqlite3')) as db:
            db.execute('begin')
            cp=json.loads(zlib.decompress(db.execute("select v from meta where k='checkpoint'").fetchone()[0]))
            s=db.execute('select previous_checkpoint,first_slot,final_checkpoint,clean from sessions order by rowid desc limit 1').fetchone()
            rows=db.execute('select count(*),count(bid) from ticks where t>?',(handoff['first_checkpoint'],)).fetchone()
            return cp,s,rows,db.execute('select count(*) from events where t>?',(handoff['first_checkpoint'],)).fetchone()[0],db.execute('select count(*) from decisions where t>?',(handoff['first_checkpoint'],)).fetchone()[0],db.execute('pragma quick_check').fetchall()
    before=read(old)[0];cp,s,rows,events,decisions,checks=read(Path(handoff['folder']))
    assert before['timestamp_ms']==s[0]==handoff['first_checkpoint'] and s[1]<=s[2]==cp['timestamp_ms'] and s[3]==1
    assert checks==[('ok',)] and cp['cohort_index']==before['cohort_index'] and cp['accounts'].keys()==before['accounts'].keys() and len(cp['accounts'])==5
    for k,v in cp['accounts'].items():
        assert all(v[n]==before['accounts'][k][n] for n in ('cash','position','pending_side','pending_reason','trades','turnover','qty','entry','gap_ms')) and not v['position'] and not v['pending_side']
    assert not events
    return dict(native_synthetic_enrolled_accounts=5,public_input_slots=rows[0],fresh_marks=rows[1],decisions=decisions,economic_events=events,
        measured_duration_seconds=(s[2]-s[1]+100)/1000,integrity='ok',clean_checkpoint=True,balances_and_enrollment_equal=True,
        termination='outer disposable resource reserve; full native warm-up unavailable')

def staged(start,end,corrected=False):
    stats=Counter();observations={};latencies={};durable={}
    for n in ('E','F10'):latencies[n]=[];durable[n]=[]
    compare=m.load_predictions();wp=m.PRIVATE/('commit-corrected.jsonl' if corrected else 'commit-witness.jsonl')
    witness={r['t']:r for r in map(json.loads,wp.read_text().splitlines())} if wp.exists() else {}
    first_live=None;hmm_diff=[];dir_diff=[];call_diff=0;paired_calls=0

    with closing(m.ro(m.PRIVATE/('staged-corrected.db' if corrected else 'staged-shadow.db'))) as cx:
        assert cx.execute('pragma quick_check').fetchall()==[('ok',)]
        for t,d,b in cx.execute('select * from observation order by t'):
            raw=zlib.decompress(b);assert hashlib.sha256(raw).hexdigest()==d;row=json.loads(raw);assert row['t']==t and start<=t<end
            stats[row['scope']]+=1
            q=row['book']
            assert q is None or q['exchange_ms']<=q['receive_ms']<=t<=q['exchange_ms']+10000
            if row['scope']=='warmup-input-only':assert t<((start+59999)//60000+30)*60000;continue
            if row['scope']=='cold-input-only':assert corrected and first_live is None;continue
            first_live=t if first_live is None else first_live
            w=witness.get(t)
            if w and w['visible_ns'] is not None:
                assert w['digest']==d;stats['witnessed']+=1
                commit=(w['visible_ns']-t*10**6)/1e6
            else:commit=None
            ref=compare.get(('B',t));observations[t]=row
            for n in ('E','F10'):
                out=row['outputs'][n];p=out['predictions']
                if ref:
                    peer=ref['outputs'][n]
                    # If the two independent consumers obtained identical causal inputs,
                    # their states and results should also match across the complete window.
                    if p or peer['predictions']:
                        stats[n+'_shared_full']+=bool(p and peer['predictions'])
                        stats[n+'_identical_forecast_and_state']+=bool(p and peer['predictions'] and p==peer['predictions'] and out['state']==peer['state'])
                        if p and peer['predictions']:
                            hmm_diff.append(sum(abs(x-y) for x,y in zip(out['state'],peer['state'])))
                            for k in p:
                                dir_diff.append(abs(p[k]['direction']-peer['predictions'][k]['direction']))
                                call_diff+=p[k]['call']!=peer['predictions'][k]['call'];paired_calls+=1
                if len(p)==5:
                    ms=(out['finished_ns']-t*10**6)/1e6;latencies[n].append(ms)
                    stats[n+'_timely']+=0<=ms<100;stats[n+'_eligible']+=1
                    if commit is not None:
                        assert commit>=ms
                        durable[n].append(commit);stats[n+'_durable_under_100ms']+=commit<100
    return dict(counts=stats,first_prospective_origin=first_live,prospective_scheduled=(end-1-first_live)//60000+1 if first_live else 0,
                common_hmm_l1=m.stats(hmm_diff),common_direction_abs_delta=m.stats(dir_diff),paired_calls=paired_calls,call_disagreements=call_diff,forecast_latency_ms={n:m.stats(l) for n,l in latencies.items()},
                independently_visible_commit_ms={n:m.stats(l) for n,l in durable.items()},
                total_scheduled=45,nominal_post=15,forecast_only=True)
def source_eof(src):
    with closing(m.ro(m.PRIVATE/(src+'.db'))) as cx:
        assert cx.execute('pragma quick_check').fetchall()==[('ok',)]
        lo,hi,c=cx.execute('select min(t),max(t),count(*) from frame').fetchone()
    with gzip.open(m.PRIVATE/(src+'.jsonl.gz'),'rt') as f:
        n=sum(json.loads(line)[2]!='disconnect' for line in f)
    finish=json.loads((m.PRIVATE/(src+'.end')).read_bytes());assert n==finish['stats']['raw']
    return dict(rows=c,first=lo,last=hi,raw_count_matches_eof=True,integrity='ok')
def production(start,end):
    path=m.PROJECT/'experiments/gate_moe_forward_five/production'
    d=path/json.loads((path/'generation.json').read_bytes())['folder']/'paper.sqlite3'
    with closing(m.ro(d)) as db:
        db.execute('begin');rows,marks=db.execute('select count(*),count(bid) from ticks where t>=? and t<?',(start,end)).fetchone()
        ds=[json.loads(zlib.decompress(b)) for b, in db.execute('select payload from decisions where t>=? and t<? order by t',(start,end))]
        last=db.execute('select max(t) from decisions where t<?',(end,)).fetchone()[0]
        latest=db.execute('select max(t) from ticks').fetchone()[0]
        cp=json.loads(zlib.decompress(db.execute("select v from meta where k='checkpoint'").fetchone()[0]))
        plan=json.loads((m.H/'operations_20270101/boundary.json').read_bytes())['cut']
        assert cp['cohort_index']==plan['cohort'] and set(cp['accounts'])==set(plan['accounts']) and len(cp['accounts'])==5 and not cp['faulted']
        return dict(ticks=rows,fresh_marks=marks,simultaneous=len(ds),timely=sum(0<=a['finished_ms']-a['timestamp_ms']<100 and len(a['predictions'])==5 for a in ds),last_decision_before_end=last,
                    latest_accounting_tick_at_audit=latest,original_enrollment_preserved=True)
def audit():
    p=json.loads((m.PRIVATE/'window.json').read_bytes());s,e=p['start'],p['end']
    return dict(staged=staged(s,e),corrected=staged(s,e,True),native=accounting(),production=production(s,e),
           sources={k:source_eof(k) for k in ('B','C','D','D2','B3','C3','D3')})
if __name__=='__main__':(m.PRIVATE/'acceptance.json').write_text(json.dumps(audit(),indent=2))
