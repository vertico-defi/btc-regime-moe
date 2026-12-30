"""Deterministically drive the changed capture, writer, replay and report path."""
import json
from pathlib import Path
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import arm
from qualify_tests import Clock,START,GEN,Wire,Stop
from comparison import compare,minute_summary


def smoke(project,folder):
    models=arm.bind(project).load()
    count=601
    for name in arm.CFG['arms']:
        models.hmm.q=models.hmm.t=None
        d=folder/name;d.mkdir(parents=True)
        clock=Clock();root=d/'fixture'
        writer=arm.Writer(root,root/'tmp/synthetic'/name,GEN,START,models,clock.now)
        def path(k):return (d/(k+'.jsonl')).open('x')
        arm.dump(d/'run.json',dict(start=START,end=START+count*100,generation=GEN))
        with path('source') as src,path('producer') as prod,path('timings') as log,patch.object(arm,'ns',clock.now),patch.object(arm,'wait_until',lambda x:setattr(clock,'stamp',x)):
            ack=-1
            for f in arm.capture(Wire(clock,count),START,count,Stop(),d,GEN):
                i=f[1]
                print(json.dumps([i,(f[2]-55)*arm.MS]),file=src)
                if name=='D':print(json.dumps([i,f[3],True,1,ack,f[3]]),file=prod)
                print(json.dumps(writer.accept(f,True)),file=log)
                if writer.ack is not None:ack=(writer.ack-START)//100
            writer.close(True)
        arm.dump(d/'final-ack.json',dict(seq=count-1,seen_ns=clock.now()))
        arm.dump(d/'outcome.json',dict(status='complete',utc_ms=clock.now()//arm.MS,usage=arm.usage()))
    result=compare(folder,models,count,{})
    assert result['paired']['full']['scheduled']==2 and result['paired']['after_initial_warmup']['scheduled']==0
    assert result['D']['committed_slots']==count and result['D']['recorded_minute_endpoints']==2
    boundaries=range(arm.CFG['warmup_slots']-1,arm.COUNT,600)
    assert len(boundaries)==90 and boundaries[-1]==71400
    mock={71400:({'timestamp_ms':1000,'finished_ms':1099},None)}
    assert minute_summary(boundaries,mock,{})==dict(scheduled=90,both_timely=0,only_A_timely=1,only_D_timely=0,neither_timely=89)
    # Tamper only a copy of the closed smoke journal and require a replay failure.
    import shutil,sqlite3
    corrupt=folder/'altered'/'D'
    shutil.copytree(folder/'D',corrupt)
    with sqlite3.connect(corrupt/'fixture/tmp/synthetic/D/paper.sqlite3') as db:
        db.execute("update captures set digest='bad' where seq=1")
    db.close()
    from reconcile import summarize
    try:summarize(corrupt,models,count,{})
    except AssertionError:pass
    else:raise AssertionError('corrupt frame was accepted')
    from report import render
    assert 'Withhold promotion' in render(result,{}, {})
    return dict(slots_per_arm=count,final_boundary_included=True,fixed_post_warmup=90,independent_replay=True,report=True,corruption_rejected=True)
if __name__=='__main__':print(json.dumps(smoke(*[Path(k).resolve() for k in sys.argv[1:]])))
