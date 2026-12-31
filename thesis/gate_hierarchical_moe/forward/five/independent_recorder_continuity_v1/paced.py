"""Short real-delay reconstruction with a labeled virtual synthetic prefix and real IPC."""
import json,multiprocessing as mp,queue,sys,time
from pathlib import Path
from unittest.mock import patch
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out))
import qualification as q
arm=q.arm
def shifted_source(tx,start,stop,folder,count,offset):
    message=arm.message
    arm.message=lambda i,stamp:message(offset+i,stamp)
    arm.source(tx,start,stop,folder,count)
def trial(name,models):
    from book import Tape
    from reconcile import unpack
    folder=out/'private'/('wall-'+name)
    folder.mkdir()
    boundary=((arm.wall()+20000)//60000+1)*60000
    start=boundary-1800000
    real_start=boundary-1000
    prefix=(real_start-start)//100
    count=66
    models.hmm.q=models.hmm.t=None
    root=folder/'fixture'
    logical=[start*arm.MS]
    now=lambda:logical[0]
    writer=arm.Writer(root,root/'tmp/synthetic'/name,'paced',start,models,now)
    tape=Tape()
    with patch.object(arm,'ns',now):
        for i in range(prefix):
            t=start+100*i
            tape.accept(arm.message(i,t-55),t-54)
            logical[0]=t*arm.MS
            writer.accept(('paced',i,t,t*arm.MS,tape.at(t)),True)
    assert writer.e.clock.streak==prefix and arm.wall()<real_start-500
    writer.clock=arm.ns
    ctx=mp.get_context('fork')
    rx,tx=ctx.Pipe(False)
    fifo=ctx.Queue(8);stop=ctx.Event();ack=ctx.Value('q',-1)
    prod=ctx.Process(target=arm.recorder,args=(rx,real_start,count,stop,folder,'paced',fifo,ack)) if name=='D' else None
    source=ctx.Process(target=shifted_source,args=(tx,real_start,stop,folder,count,prefix))
    if prod:prod.start()
    source.start();tx.close()
    if prod:rx.close()
    frames=None if prod else arm.capture(rx,real_start,count,stop,folder,'paced')
    delays={2:245,9:450,30:135,45:1200}
    pauses={};output=[]
    try:
        while True:
            if prod:
                try:f=fifo.get(timeout=.15)
                except queue.Empty:
                    if not prod.is_alive():break
                    continue
            else:
                f=next(frames,None)
                if f is None:break
            gen,seq,t,cap,book=f
            row=writer.accept((gen,prefix+seq,t,cap,book),True)
            output.append(row)
            if writer.ack is not None:ack.value=(writer.ack-real_start)//100
            if seq in delays:
                prior=time.monotonic_ns();time.sleep(delays[seq]/1000)
                pauses[seq]=(time.monotonic_ns()-prior)/1e6
        source.join(2)
        assert source.exitcode==0
        if prod:
            prod.join(2)
            assert prod.exitcode==0
        assert set(pauses)==set(delays)
        seqs=[r[0]-prefix for r in output]
        assert seqs==sorted(set(seqs)) and all(pauses[i]>=requested for i,requested in delays.items())
        dec=[unpack(r[0]) for r in writer.j.db.execute('select payload from decisions where t>=?',(real_start,))]
        late=sum(all(v==0 for v in a['prepared_entry_intents']['five'].values()) for a in dec)
        dropped=[]
        if prod:
            offers=[json.loads(l) for l in (folder/'producer.jsonl').read_text().splitlines()]
            assert [r[0] for r in offers if r[2]]==seqs and len(offers)==count
            dropped=[r[0] for r in offers if not r[2]]
            assert dropped and all(i>45 for i in dropped)
            assert list(range(46))==seqs[:46] and len(dec)==1
            a=dec[0]
            assert a['timestamp_ms']==boundary and a['finished_ms']-boundary>=100 and not a['on_time']
        assert all(r[1]<=r[2] and all(x>=r[2] for x in r[6]) for r in output)
        actual={r[0]:r for r in output}
        ev=[unpack(r[0]) for r in writer.j.db.execute('select payload from events where t>=?',(real_start,))]
        for e in ev:
            if e['event'] in ('entry','signal'):
                ix=(e['t']-start)//100
                assert actual[ix][6][arm.ROSTER.index(e['policy'])]<(e['t']+100)*arm.MS
        writer.close(True)
        from reconcile import db_read
        with db_read(writer.j.folder/'paper.sqlite3') as db:
            assert db.execute('pragma integrity_check').fetchone()==('ok',)
            assert db.execute('select count(*) from captures').fetchone()==(len(seqs)+prefix,)
        assert len((folder/'receipts.jsonl').read_text().splitlines())==count
        result=dict(prefix_virtual_slots=prefix,wall_slots=count,captured=len(seqs),omitted=sorted(set(range(count))-set(seqs)),
            deliberate_overflow_drops=dropped,source_emitted=count,receipt_count=count,pauses_ms=pauses,
            minute_finish_delay_ms=[a['finished_ms']-boundary for a in dec],late_execution_slots=sum(max(r[6])>=(start+r[0]*100+100)*arm.MS for r in output),
            entries=sum(e['event']=='entry' for e in ev),signals=sum(e['event']=='signal' for e in ev),bounded_offer_reconciled=bool(prod),integrity=True)
        arm.dump(folder/'summary.json',result)
        return result
    finally:
        stop.set()
        for p in (source,prod):
            if p is not None:p.join(2)
        if not prod:rx.close()
if __name__=='__main__':
    models=arm.bind(q.BASE.parents[1]).load()
    result={name:trial(name,models) for name in ('D','A')}
    arm.dump(out/'paced.json',result)
    print(json.dumps(result))
