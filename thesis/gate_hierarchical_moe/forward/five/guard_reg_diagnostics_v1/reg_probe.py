"""One imposed omitted interior slot on two independent, synthetic, frozen paths."""
import copy
import json
from pathlib import Path
import sys
from unittest.mock import patch
import numpy as np


def probe(project,prior,folder):
    sys.path.insert(0,str(prior))
    import arm
    from qualify_tests import Clock,START,GEN,Wire,Stop
    from reconcile import same,summarize
    batches={};stats={}
    count=42000
    for name in ('D','A'):
        models=arm.bind(project).load()
        d=folder/name;d.mkdir(parents=True,exist_ok=False)
        clock=Clock();root=d/'fixture'
        writer=arm.Writer(root,root/'tmp/synthetic'/name,GEN,START,models,clock.now)
        arm.dump(d/'run.json',dict(start=START,end=START+count*100,generation=GEN))
        def log(k):return (d/(k+'.jsonl')).open('x')
        with log('source') as src,log('producer') as prod,log('timings') as timing,patch.object(arm,'ns',clock.now),patch.object(arm,'wait_until',lambda x:setattr(clock,'stamp',x)):
            ack=-1
            for frame in arm.capture(Wire(clock,count),START,count,Stop(),d,GEN):
                i=frame[1];t=frame[2]
                print(json.dumps([i,(t-55)*arm.MS]),file=src)
                if name=='A' and i==20456:continue
                if name=='D':print(json.dumps([i,frame[3],True,1,ack,frame[3]]),file=prod)
                print(json.dumps(writer.accept(frame,True)),file=timing)
                if writer.ack is not None:ack=(writer.ack-START)//100
            writer.close(True)
        arm.dump(d/'final-ack.json',dict(seq=count-1,seen_ns=clock.now()))
        arm.dump(d/'outcome.json',dict(status='complete',utc_ms=clock.now()//arm.MS,usage=arm.usage()))
        s,batches[name]=summarize(d,arm.bind(project).load(),count,{})
        stats[name]={k:s[k] for k in ('valid_slots','slot_omissions','eligible','hmm_resets','signals','entries','exits','gap_exits','pending_entries_at_cutoff','open_positions_at_cutoff','checkpoint_reconciled')}
    a,d=batches['A'],batches['D']
    assert [i//600 for i in sorted(d)]==list(range(30,70))
    assert [i//600 for i in sorted(a)]==list(range(30,35))+list(range(65,70))
    natural=[];diagnostic=arm.bind(project).load()
    for i in sorted(a):
        aa,fa=a[i];dd,fd=d[i]
        assert same(fa,fd)
        def initial(rows,action):
            last=rows.get(i-600)
            assert action['state_reset']==(last is None)
            return diagnostic.hmm.pi.copy() if last is None else np.array(last[0]['state'])@diagnostic.hmm.transition
        pa,pd=initial(a,aa),initial(d,dd)
        assert all(same(aa['predictions'][k],dd['predictions'][k]) for k in arm.ROSTER if k!='REG')
        previous=a.get(i-600)
        for f in (fa,fd):
            diagnostic.hmm.q=None if previous is None else np.array(previous[0]['state'])
            diagnostic.hmm.t=None if previous is None else previous[0]['timestamp_ms']
            recomputed=diagnostic.infer(f)
            assert same(recomputed['state'],aa['state']) and same(recomputed['predictions'],aa['predictions'])
        if same(pa,pd):assert same(aa['predictions'],dd['predictions'])
        row=dict(minute=i//600,reset_A=aa['state_reset'],reset_D=dd['state_reset'],
                 prior_A=pa.tolist(),prior_D=pd.tolist(),posterior_delta_D_minus_A=(np.array(dd['state'])-aa['state']).tolist(),
                 direction_delta_D_minus_A=dd['predictions']['REG']['direction']-aa['predictions']['REG']['direction'],
                 calls_equal={k:aa['predictions'][k]['call']==dd['predictions'][k]['call'] for k in arm.ROSTER})
        natural.append(row)
    (folder/'natural-private.json').write_text(json.dumps(natural))
    return dict(paths=stats,common=len(natural),control_skipped=len(d)-len(a),same_prior_exact=len(natural),
                all_inputs_identical=True,stateless_policy_matches=4*len(natural),
                initial_calls_equal=all(all(v['calls_equal'].values()) for v in natural[:5]),
                recovery=[dict(minute=v['minute'],reset_A=v['reset_A'],reset_D=v['reset_D'],
                         prior_linf=max(abs(x-y) for x,y in zip(v['prior_A'],v['prior_D'])),
                         posterior_linf=max(map(abs,v['posterior_delta_D_minus_A'])),
                         direction_delta_D_minus_A=v['direction_delta_D_minus_A'],reg_call_equal=v['calls_equal']['REG']) for v in natural[5:]])
if __name__=='__main__':print(json.dumps(probe(*(Path(k).resolve() for k in sys.argv[1:])),indent=2))
