"""Feed three previously verified committed feature vectors through the candidate veto into a disposable ledger."""
import json,os,sqlite3,sys,time,zlib
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tests'),str(ROOT/'candidate-host')]
from test_admission import accounting
def run():
    assert int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))>=5*1024**2
    for kind,limits in [('memory',(1,.5)),('io',(5,1))]:
        assert all(float(x.split()[1].split('=')[1])<lim for x,lim in zip((Path('/proc/pressure')/kind).read_text().splitlines(),limits,strict=True))
    accepted=json.loads((ROOT.parent/'operations_20270101_v3/accepted.json').read_bytes())['report']
    times=[x['t'] for x in accepted['decisions']['last_three']]
    prod=ROOT.parents[2]/'experiments/gate_moe_forward_five/production'
    path=prod/json.loads((prod/'generation.json').read_bytes())['folder']/'paper.sqlite3'
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        records=[json.loads(zlib.decompress(b)) for b, in db.execute('select payload from decisions where t between ? and ? order by t',(times[0],times[-1]))]
        prior=db.execute('select t,payload from decisions where t<? order by t desc limit 1',(times[0],)).fetchone()
    with accounting() as (w,tick,pages,_,accounts,_):
        import five_models,numpy as np
        model=five_models.load()
        if prior:model.hmm.t=prior[0];model.hmm.q=np.array(json.loads(zlib.decompress(prior[1]))['state'])
        w.processor.engine.models=model
        measured=[]
        for t,record in zip(times,records,strict=True):
            row=dict(record['features'])
            assert row['timestamp_ms']==t
            for key in ('signals','X0','L1','price_extra','hmm_emission'):row[key]=np.asarray(row[key],dtype=np.float64)
            # Known eligible source row, no execution price and no permission to enter.
            w.processor.engine.clock.tick=lambda slot,book:row if slot==t else None
            before=time.perf_counter_ns()
            action,events=w.tick(t,None,lambda:t+(time.perf_counter_ns()-before)//10**6,False)
            measured.append((time.perf_counter_ns()-before)/1e6)
            assert not events and not action['risk_allowed'] and not action['on_time'] and action['forecast_timely']
            for key in ('predictions','heads','economic_heads','state','state_reset'):
                assert json.dumps(action[key],sort_keys=True)==json.dumps(record[key],sort_keys=True),key
            assert all(a.cash==10000 and not a.position and not a.pending_side for a in accounts.values())
    return dict(origins=3,matched_outputs=15,hmm_and_heads_equal=True,forecast_only=True,local_tick_duration_ms=measured)
if __name__=='__main__':print(json.dumps(run()))
