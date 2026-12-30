"""Non-market deterministic checks of the paced capture and accounting paths."""
import argparse
import copy
import json
from pathlib import Path
import queue
import sqlite3
import sys
import zlib
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import arm

START=60_000
GEN='synthetic-generation'
class Clock:
    def __init__(self):self.stamp=(START-100)*arm.MS
    def now(self):return self.stamp
class Wire:
    def __init__(self,clock,count):
        self.clock,self.count,self.i=clock,count,0
    def poll(self,seconds):
        at=(START+self.i*100-55)*arm.MS
        self.clock.stamp=min(max(at,self.clock.stamp),self.clock.stamp+round(seconds*1e9))
        return self.i<self.count and self.clock.stamp>=at
    def recv(self):
        i=self.i;self.i+=1
        at=(START+i*100-55)*arm.MS
        return i,at,arm.message(i,at//arm.MS)
class Stop:
    def is_set(self):return False

def paired(folder,models):
    count=19201
    summaries=[]
    for name in ('control','fifo'):
        clock=Clock();root=folder/name/'fixture'; logs=folder/name
        logs.mkdir(exist_ok=False)
        writer=arm.Writer(root,root/'tmp/synthetic'/name,GEN,START,copy.copy(models),clock.now)
        writer.e.models  # scorer retains its independent HMM object below
        fifo=queue.Queue(8)
        with patch.object(arm,'ns',clock.now),patch.object(arm,'wait_until',lambda x:setattr(clock,'stamp',x)):
            for frame in arm.capture(Wire(clock,count),START,count,Stop(),logs,GEN):
                if name=='fifo':
                    assert arm.offer(fifo,frame)
                    frame=fifo.get_nowait()
                writer.accept(frame,True)
        writer.close(True)
        with sqlite3.connect(writer.j.folder/'paper.sqlite3') as db:
            scores=db.execute('select t,payload from decisions order by t').fetchall()
            assert len(scores)==3
            summaries.append((scores,db.execute('select * from events order by t,account,ordinal').fetchall(),
                              db.execute("select v from meta where k='checkpoint'").fetchone(),
                              db.execute('select * from captures order by seq').fetchall()))
        models.hmm.q=models.hmm.t=None
    assert summaries[0]==summaries[1]
    return dict(valid_slots=count,exact_full_batches=3,exact_policy_records=15,accounting_events=len(summaries[0][1]),
                identical_checkpoint=True,identical_capture_rows=True)

def faults(folder,models):
    from book import Tape
    from features import Clock as FrozenClock
    root=folder/'fault'/'fixture'
    clock=Clock()
    def open_writer():
        models.hmm.t=models.hmm.q=None
        return arm.Writer(root,root/'tmp/synthetic/fault',GEN,START,models,clock.now)
    w=open_writer()
    tape=Tape()
    def frame(i,delay=0,invalid=False):
        t=START+i*100;r=t-30
        if invalid:tape.invalidate(r)
        else:tape.accept(arm.message(i,r-10),r)
        clock.stamp=(t+delay)*arm.MS
        return GEN,i,t,t*arm.MS,tape.at(t)
    def account():return w.e.cohorts['five']['accounts']['VOL']
    def refuse(fn):
        try:fn()
        except (ValueError,RuntimeError,sqlite3.Error):return
        raise AssertionError('expected rejection')
    # Forced pending state is created only in this execution fixture.
    w.accept(frame(0),True)
    account().pending_side=1
    w.accept(frame(1,150),True)
    assert not account().position and not account().pending_side
    account().pending_side=1
    w.accept(frame(2),True)
    assert account().position==1
    w.accept(frame(3,120),True)
    assert account().position==1 and account().gap_ms==START+300
    w.accept(frame(4),True)
    assert account().position==0 and account().trades==1
    w.accept(frame(5,invalid=True),True)
    assert w.e.clock.streak==0
    # Roll back a real failed SQLite COMMIT, including a provisional entry.
    w.j.db.execute('pragma foreign_keys=ON')
    w.j.db.executescript('create table parent_test(k integer primary key); create table fault_test(k references parent_test(k) deferrable initially deferred);')
    w.j.db.execute('insert into fault_test values (1)')
    account().pending_side=-1
    refuse(lambda:w.accept(frame(6),True))
    w.close(False)
    w=open_writer()
    assert w.ack==START+500 and not account().position
    assert w.j.db.execute('select count(*) from captures where seq=6').fetchone()==(0,)
    # Lost producer frames after a consumer interruption. The first new record exposes the gap.
    f=frame(10)
    def lost_ack():raise RuntimeError('fixture crash after durable commit')
    refuse(lambda:w.accept(f,True,lost_ack))
    w.close(False)
    w=open_writer()
    checkpoint=w.e.snapshot()
    assert w.ack==f[2] and w.accept(f,True)=='already_committed' and w.e.snapshot()==checkpoint
    assert w.e.missed>=4 and w.e.clock.streak==1
    refuse(lambda:w.accept((GEN,10,f[2],f[3]+1,None),True))
    refuse(lambda:w.accept(('old-generation',*f[1:]),True))
    refuse(lambda:w.accept((GEN,9,f[2]-100,f[3]-100*arm.MS,None),True))
    account().pending_side=-1
    w.accept(frame(11),False)
    assert not account().position and not account().pending_side
    w.close(True)
    with sqlite3.connect(root/'tmp/synthetic/fault/paper.sqlite3') as db:
        events=[json.loads(zlib.decompress(b))['event'] for b, in db.execute('select payload from events')]
        assert events.count('entry')==events.count('exit')==1 and db.execute('pragma integrity_check').fetchone()==('ok',)
    fifo=queue.Queue(8)
    for i in range(8):assert arm.offer(fifo,i)
    assert not arm.offer(fifo,8) and [fifo.get_nowait() for _ in range(8)]==list(range(8))
    # An actual source pipe closes before its promised sequence completes.
    import multiprocessing as mp
    rx,tx=mp.Pipe(False);tx.close()
    with patch.object(arm,'ns',lambda:(START-1)*arm.MS):
        refuse(lambda:next(arm.capture(rx,START,2,Stop(),folder,'dead')))
    rx.close()
    fresh=FrozenClock(*models.reference.head[42][:2]);fresh.tick(START,None)
    refuse(lambda:fresh.tick(START-100,None))
    return dict(overflow=True,invalidation=True,clock_regression=True,producer_loss=True,consumer_reopen=True,
                pending_late_canceled=True,exposed_gap_exit_once=True,failed_durable_commit_rolled_back=True,
                durable_replay_idempotent=True,changed_duplicate_rejected=True,loss_explicit=True,
                pending_veto_canceled=True)

if __name__=='__main__':
    project,folder=map(lambda x:Path(x).resolve(),sys.argv[1:])
    models=arm.bind(project).load()
    print(json.dumps(dict(no_stall=paired(folder,models),faults=faults(folder,models)),indent=2))
