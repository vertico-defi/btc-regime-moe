"""Reconcile prospective endpoint receipts against durable frames and the untouched full inference implementation."""
from collections import Counter,deque
from contextlib import closing
from copy import copy,deepcopy
from pathlib import Path
import json,sqlite3,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import metrics as m
from policies import AGES
from common import models,ordinary
from compare import endpoint_row
sys.path.insert(0,str(HERE.parent/'host'))
from continuity import FeatureClock

def verify():
    from collect45 import guard
    guard()
    plan=json.loads((m.PRIVATE/'window.json').read_bytes());start,end=plan['start'],plan['end']
    recorded=m.load_predictions();base=models();report={}
    for source in 'ABCD':
        history=deque(maxlen=31);last=None;previous=None;prior=None;strict_clock=None
        frames=m.load_frames(source,start,end);counts=Counter();reasons={n:Counter() for n in AGES}
        runs={n:[] for n in AGES};current={};engines={}
        with closing(sqlite3.connect(':memory:')) as scratch:
            for t in range(start,end,100):
                f=frames.get(t);strict=False
                if f:
                    cap,s,ep,book,_,__=f
                    if s!=previous:
                        history.clear();engines={n:copy(base) for n in AGES}
                        for model in engines.values():model.hmm=deepcopy(base.hmm)
                        strict_clock=FeatureClock([0.]*3,[1.]*3,scratch,s);previous=s
                    if prior!=(s,ep):last=None
                    prior=(s,ep)
                    if book or source!='A':last=book
                    usable=book if book and t-book['exchange_ms']<=2000 else None
                    strict_clock.frames={t:((s,ep),usable,0,0)}
                    strict=strict_clock.tick(t,usable) is not None
                    feature=last if last and t-last['exchange_ms']<=10000 else None
                else:
                    last=None;feature=None;cap=None
                if t%60000:continue
                history.append((t,feature));r=recorded.get((source,t))
                if r and r['cap'] is None and cap is not None:
                    assert r['book_ref'] is None and not any(v['predictions'] for v in r['outputs'].values())
                    counts['committed_frame_unseen_by_router']+=1;r=None
                if not r:
                    counts['absent_forecast_receipt']+=1
                else:
                    assert r['cap']==cap and r['strict']==strict and r['book_ref']==([feature[k] for k in ('id','exchange_ms','receive_ms')] if feature else None),(source,t,'source mismatch')
                    counts['endpoint_provenance_matches']+=1
                after=t>=((start+59999)//60000+30)*60000
                for n,age in AGES.items():
                    def usable_at(x,q):return q is not None and 0<=x-q['exchange_ms']<=age
                    available=len(history)==31 and all(usable_at(x,q) for x,q in history) and (n!='S' or strict)
                    if available:counts[n+'_projected_from_committed_history']+=1
                    if available and not r:counts[n+'_eligible_without_receipt']+=1
                    reason=None
                    if not r:reason='forecast_reader_absent'
                    elif not usable_at(t,feature):reason='current_endpoint_missing_or_expired'
                    elif len(history)<31:reason='generation_or_initial_warmup'
                    elif not all(usable_at(x,q) for x,q in history):reason='earlier_endpoint_missing_or_expired'
                    elif n=='S' and not strict:reason='additional_production_clock_requirement'
                    else:
                        p=engines[n];vec=endpoint_row(t,[float(q['mid']) for _,q in history],[tuple(float(q[k]) for k in ('bid','bid_size','ask','ask_size')) for _,q in list(history)[-2:][::-1]],p)
                        truth=ordinary(p.infer(vec));v=r['outputs'][n]
                        assert truth['predictions']==v['predictions'] and truth['state']==v['state'] and truth['state_reset']==v['reset'],(source,t,n,'frozen oracle mismatch')
                        counts[n+'_exact_batches']+=1
                        reason='timely' if 0<=v['finish_ns']-t*10**6<100000000 else 'missed_deadline'
                    if r and reason not in ('timely','missed_deadline'):
                        assert not r['outputs'][n]['predictions'],(source,t,n,'unjustified output')
                    if after:
                        reasons[n][reason]+=1
                        if current.get(n)!=reason:runs[n].append([t,t,reason]);current[n]=reason
                        else:runs[n][-1][1]=t
        report[source]=dict(counts=counts,post_origin_classification=reasons,post_intervals=runs)
    # A cold suffix has its own HMM. Compare each candidate to its own causal
    # state oracle before interpreting a difference between two candidates.
    import hashlib,zlib
    for filename in ('staged-shadow.db','staged-corrected.db'):
        result=Counter();prev=None;session=None;hist=deque(maxlen=31)
        with closing(m.ro(m.PRIVATE/filename)) as db:
            for t,d,b in db.execute('select * from observation order by t'):
                raw=zlib.decompress(b);assert hashlib.sha256(raw).hexdigest()==d;entry=json.loads(raw)
                if session!=entry['session']:
                    session=entry['session'];hist.clear();engines={n:copy(base) for n in ('E','F10')}
                    for model in engines.values():model.hmm=deepcopy(base.hmm)
                if prev is not None and t!=prev+60000:hist.clear()
                prev=t;hist.append((t,entry['book']))
                if entry['scope']!='forecast-only':continue
                for n,p in engines.items():
                    v=entry['outputs'][n];age=AGES[n]
                    if len(hist)<31 or any(q is None or t0-q['exchange_ms']>age for t0,q in hist):
                        assert not v['predictions'];result[n+'_unavailable_verified']+=1;continue
                    row=endpoint_row(t,[float(q['mid']) for _,q in hist],[tuple(float(q[k]) for k in ('bid','bid_size','ask','ask_size')) for _,q in list(hist)[-2:][::-1]],p)
                    truth=ordinary(p.infer(row))
                    assert truth['state']==v['state'] and truth['predictions']==v['predictions'] and truth['state_reset']==v['reset']
                    result[n+'_exact_batches']+=1
        report[filename.replace('.db','')]=dict(counts=result)
    return report
if __name__=='__main__':(m.PRIVATE/'oracle.json').write_text(json.dumps(verify(),indent=2))
