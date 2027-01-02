"""Replay the closed B tape through the staged Worker, real frozen engine and disposable SQLite ledger."""
from contextlib import closing
from pathlib import Path
import json,sys,zlib
HERE=Path(__file__).resolve().parent
I=HERE.parent/'operations_20270102_endpoint'
sys.path[:0]=[str(HERE),str(I),str(I/'candidate-host'),str(I/'tests')]
import metrics as m
from modeled import delivery
from test_admission import accounting
from policies import BASE
from common import models
from endpoint_clock import EndpointClock
from collect45 import guard

def run():
    guard();p=json.loads((m.PRIVATE/'window.json').read_bytes());s,e=p['start'],p['end'];frames=m.load_frames('B',s,e)
    timings=delivery();pred=m.load_predictions();out=dict(input_slots=0,genuine_executable_marks=0,inference=0,economic_events=0)
    with accounting() as (w,tick,pages,_,accounts,parent):
        j=w.processor.journal;engine=w.processor.engine;model=models();engine.models=model
        engine.clock=EndpointClock(*model.reference.head[42][:2],j.db,j.session_id)
        for t in range(s,e,100):
            if (t-s)%60000==0:guard()
            f=frames.get(t);q=f[3] if f else None
            if q and t-q['exchange_ms']>2000:q=None
            engine.clock.frames={t:((f[1],f[2]),q,0,0)} if f else {}
            v=timings.get(('B',t));visible=bool(q and v and t*10**6<=v<(t+100)*10**6 and v/1e6-q['exchange_ms']<=2000)
            ref=pred.get(('B',t),{}).get('outputs',{}).get('E',{})
            allow=visible and (t%60000!=0 or (len(ref.get('predictions',{}))==5 and ref['finish_ns']<(t+100)*10**6))
            action,events=w.tick(t,q if visible else None,lambda:t+int((v-t*10**6)//10**6) if visible else t+99,allow)
            out['input_slots']+=1;out['genuine_executable_marks']+=visible;out['inference']+=bool(action);out['economic_events']+=len(events)
            if action:assert action['predictions']==ref['predictions'] and not action['enrolled']
        j.flush_cohort(engine.snapshot());assert not j.db.in_transaction and j.db.execute('pragma quick_check').fetchall()==[('ok',)]
        snap=json.loads(zlib.decompress(j.get('checkpoint')))
        assert snap['timestamp_ms']==e-100 and not snap['faulted'] and len(snap['accounts'])==5
        a=json.loads((m.PRIVATE/'modeled.json').read_bytes())['B']['E']
        assert abs(sum(v['cash']-10000 for v in snap['accounts'].values())-a['total_cash_change'])<1e-8
        assert sum(bool(v['position']) for v in snap['accounts'].values())==a['final_open_positions'] and sum(bool(v['pending_side']) for v in snap['accounts'].values())==a['pending_entries']
        out.update(ledger_integrity='ok',unchanged_roster=5,accounting_reconciled=True)
    return out
if __name__=='__main__':(m.PRIVATE/'paper-replay.json').write_text(json.dumps(run(),indent=2))
