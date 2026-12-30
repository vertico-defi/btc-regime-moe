"""Actual abrupt exits confined to two disposable fixture transactions."""
import json
import multiprocessing as mp
import os
from pathlib import Path
import sqlite3
import sys
import time
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
import arm

def run(root,stage,tx):
    from book import Tape
    start=60000
    model=SimpleNamespace(reference=SimpleNamespace(head={42:([0,0,0],[1,1,1])}),
                          hmm=SimpleNamespace(t=None,q=None),infer=lambda row:None)
    current=[start]
    writer=arm.Writer(root,root/'tmp/synthetic/journal','generation',start,model,lambda:current[0]*arm.MS)
    def frame(i):
        t=start+i*100;current[0]=t
        tape=Tape()
        tape.accept(arm.message(i,t-50),t-40)
        return ('generation',i,t,t*arm.MS,tape.at(t))
    def commit_crash():os._exit(73)
    if stage=='die_after_commit':
        writer.accept(frame(0),True)
        writer.e.cohorts['five']['accounts']['FIX'].pending_side=1
        writer.accept(frame(1),True,commit_crash)
        raise AssertionError('acknowledgement escaped')
    if stage=='die_before_commit':
        assert writer.accept(frame(1),True)=='already_committed'
        writer.accept(frame(2),True)
        assert writer.j.db.in_transaction
        os._exit(74)
    assert writer.ack==start+100 and writer.accept(frame(1),True)=='already_committed'
    writer.accept(frame(4),True)
    assert writer.e.missed==2 and writer.e.cohorts['five']['accounts']['FIX'].trades==1
    writer.close(True)
    tx.send('ack after recovered gap exit')
    tx.close()

def main(project,dest):
    sys.path[:0]=[str(project/'experiments/gate_moe_forward_five/src'),str(project/'experiments/gate_moe_forward_expanded/src')]
    root=dest/'fixture';ctx=mp.get_context('fork')
    rx,tx=ctx.Pipe(False)
    for stage,code in [('die_after_commit',73),('die_before_commit',74),('reopen',0)]:
        proc=ctx.Process(target=run,args=(root,stage,tx));proc.start();proc.join(10)
        assert proc.exitcode==code
        if code:assert not rx.poll()
    assert rx.poll() and rx.recv()=='ack after recovered gap exit'
    with sqlite3.connect((root/'tmp/synthetic/journal/paper.sqlite3').as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        seq=[v for v, in db.execute('select seq from captures order by seq')]
        assert seq==[0,1,4] and db.execute('pragma integrity_check').fetchone()==('ok',)
    # Loss of the actual independently scheduled recorder has a nonzero exit.
    rx,tx=ctx.Pipe(False)
    start=(arm.wall()//100+3)*100
    fifo=ctx.Queue(8);stop=ctx.Event();ack=ctx.Value('q',-1)
    proc=ctx.Process(target=arm.recorder,args=(rx,start,8,stop,dest,'g',fifo,ack))
    # Close all producer-side write descriptors in the child by creating a broken stream before fork.
    tx.send((0,arm.ns(),arm.message(0,arm.wall()-5)))
    tx.close();proc.start();proc.join(4)
    assert proc.exitcode and not proc.is_alive()
    print(json.dumps(dict(process_exits=[73,74],observed_acks=1,recovered_cursor_seq=1,
                          missing_sequences=2,committed_once=seq,producer_failure_detected=True)))

if __name__=='__main__':main(*[Path(v).resolve() for v in sys.argv[1:]])
