"""Accelerated deterministic comparison through the verified capture, FIFO, writer and replay."""
from contextlib import ExitStack
from pathlib import Path
import json
import queue
import sys
from unittest.mock import patch

OUT=Path(__file__).resolve().parent
BASE=OUT.parent
OLD=BASE/'recorder_recovery_20261230T202604Z'
sys.path.insert(0,str(OLD))
import arm
from qualify_tests import Clock, Wire, Stop, START, GEN
from comparison import compare

def simulate(folder,models):
    folder.mkdir()
    name=folder.name
    models.hmm.q=models.hmm.t=None
    capture=Clock()
    consumer=Clock()
    root=folder/'fixture'
    writer=arm.Writer(root,root/'tmp/synthetic'/name,GEN,START,models,consumer.now)
    count=arm.COUNT
    arm.dump(folder/'run.json',dict(start=START,end=START+count*100,generation=GEN))
    fifo=queue.Queue(arm.CFG['fifo_slots'])
    available=0
    peak=0
    with ExitStack() as stack:
        def file(n):return stack.enter_context((folder/(n+'.jsonl')).open('x'))
        src,prod,log,stalls=[file(n) for n in ('source','producer','timings','stalls')]
        def row(f,v):print(json.dumps(v,separators=(',',':')),file=f)
        for i in range(count):row(src,[i,(START+i*100-55)*arm.MS])
        stack.enter_context(patch.object(arm,'ns',capture.now))
        stack.enter_context(patch.object(arm,'wait_until',lambda x:setattr(capture,'stamp',x)))
        def consume(frame):
            nonlocal available
            consumer.stamp=max(available,frame[3])+3*arm.MS
            with patch.object(arm,'ns',consumer.now):
                r=writer.accept(frame,True)
            row(log,r)
            available=consumer.stamp
            pause=arm.STALL.get(frame[1])
            if pause:
                row(stalls,[frame[1],available,available+pause*arm.MS,pause*arm.MS])
                available+=pause*arm.MS
        for frame in arm.capture(Wire(capture,count),START,count,Stop(),folder,GEN):
            if name=='A':
                consume(frame)
                capture.stamp=available
            else:
                while not fifo.empty() and available<=frame[3]:consume(fifo.get_nowait())
                ok=arm.offer(fifo,frame)
                ack=-1 if writer.ack is None else (writer.ack-START)//100
                # The virtual producer can only see acknowledgements that already occurred.
                if writer.ack is not None and consumer.stamp>frame[3]:ack=visible
                visible=ack
                row(prod,[frame[1],frame[3],ok,fifo.qsize(),ack,frame[3]])
                assert ok
                peak=max(peak,fifo.qsize())
                if available<=frame[3]:consume(fifo.get_nowait())
        while not fifo.empty():consume(fifo.get_nowait())
    writer.close(True)
    arm.dump(folder/'final-ack.json',dict(seq=count-1,seen_ns=consumer.stamp))
    arm.dump(folder/'outcome.json',dict(status='complete',utc_ms=consumer.stamp//arm.MS,usage=arm.usage()))
    return peak

def main():
    project=BASE.parents[1]
    models=arm.bind(project).load()
    root=OUT/'private/deterministic'
    root.mkdir()
    peaks={n:simulate(root/n,models) for n in ('D','A')}
    from analyze import reconcile
    reconcile(root,models)
    print(json.dumps(dict(high_water=peaks)))
if __name__=='__main__':main()
