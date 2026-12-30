"""Identical predecision journal twins, with a genuine frozen-model entry call."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parent))
import arm
from qualify_tests import START,GEN
from reconcile import db_read,unpack


def tests(project,folder):
    models=arm.bind(project).load()
    from book import parse_book
    origin=arm.CFG['warmup_slots']-1
    now=[0];trace=[]
    def clock():
        if trace:now[0]=trace.pop(0)
        return now[0]
    def frame(i):
        t=START+i*100
        return GEN,i,t,t*arm.MS,parse_book(arm.message(i,t-55),t-54)
    def writer(root):
        models.hmm.t=models.hmm.q=None
        return arm.Writer(root,root/'tmp/synthetic/twin',GEN,START,models,clock)
    base=folder/'base/fixture'
    w=writer(base)
    for i in range(origin):
        f=frame(i);now[0]=f[3]
        w.accept(f,True)
    w.close(True)
    dbfile=Path('tmp/synthetic/twin/paper.sqlite3')
    initial_hash=hashlib.sha256((base/dbfile).read_bytes()).hexdigest()
    outputs={}
    t=frame(origin)[2]
    for label,finish in [('on_time',99),('cutoff',100),('backlog',147),('execution_crossing',99),('next_slot_late',5),('risk_veto',5),('exposed_stale',5)]:
        root=folder/label/'fixture'
        (root/dbfile).parent.mkdir(parents=True)
        shutil.copyfile(base/dbfile,root/dbfile)
        assert hashlib.sha256((root/dbfile).read_bytes()).hexdigest()==initial_hash
        w=writer(root)
        assert w.e.clock.streak==origin and not any(a.pending_side or a.position for a in w.e.cohorts['five']['accounts'].values())
        offsets=[finish]*5 if label!='execution_crossing' else [99,99,100,100,100]
        trace[:]=[(t+x)*arm.MS for x in [0,finish,*offsets]]
        w.accept(frame(origin),True)
        assert not trace
        act=unpack(w.j.db.execute('select payload from decisions where t=?',(t,)).fetchone()[0])
        calls={k:act['predictions'][k]['call'] for k in arm.ROSTER}
        prepared=act['prepared_entry_intents']['five']
        assert calls==prepared and calls['FIX'] and calls['NET'] and act['risk_allowed'] and act['finished_ms']==t+finish
        assert act['on_time']==(finish<100)
        def reopen():
            nonlocal w
            w.close(False);w=writer(root)
        reopen()
        for delta in [1,2,3,4]:
            ns=(t+delta*100)*arm.MS
            if label=='next_slot_late' and delta==1:ns+=100*arm.MS
            if label=='exposed_stale' and delta==2:ns+=101*arm.MS
            now[0]=max(now[0],ns)
            w.accept(frame(origin+delta),not (delta==1 and label=='risk_veto'))
            if delta==2 and label=='exposed_stale':reopen()
        assert all(not a.pending_side for a in w.e.cohorts['five']['accounts'].values())
        w.close(True)
        db=db_read(root/dbfile)
        events=[unpack(b) for b, in db.execute('select payload from events where t>=? order by t,account,ordinal',(t,))]
        db.close()
        for j,k in enumerate(arm.ROSTER):
            es=[e for e in events if e['policy']==k]
            sig=int(bool(calls[k]) and finish<100 and offsets[j]<100)
            fills=sig if label not in ('risk_veto','next_slot_late') else 0
            assert sum(e['event']=='signal' for e in es)==sig
            assert sum(e['event']=='cancel_entry' for e in es)==sig-fills
            assert [e['t'] for e in es if e['event']=='entry']==([t+100] if fills else [])
            assert [e['reason'] for e in es if e['event']=='exit']==(['gap'] if fills and label=='exposed_stale' else [])
        outputs[label]=dict(finish_ms=finish,raw_nonzero=sum(map(bool,calls.values())),prepared_nonzero=sum(map(bool,prepared.values())),
                           signals=sum(e['event']=='signal' for e in events),fills=sum(e['event']=='entry' for e in events),
                           cancellations=sum(e['event']=='cancel_entry' for e in events),gap_exits=sum(e['event']=='exit' for e in events),
                           pending_at_close=0)
    assert outputs['execution_crossing']['fills']==1 and outputs['on_time']['fills']==3
    return outputs


if __name__=='__main__':
    project,folder=[Path(x).resolve() for x in sys.argv[1:]]
    print(json.dumps(tests(project,folder)))
