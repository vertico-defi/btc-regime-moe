"""Synthetic recorder timing experiment, independent of the deployment candidate."""
import json
import multiprocessing as mp
from pathlib import Path
import queue
import statistics
import sys
import time

def now():
    return time.time_ns()//1_000_000


def until(stamp):
    time.sleep(max(0,(stamp-now())/1000))


def capture(out, start, n, source):
    sys.path.insert(0,str(source))
    from book import Tape
    tape=Tape()
    for i in range(n):
        t=start+100*i
        until(t-35)
        received=now()
        # Each synthetic exchange update is received independently of the consumer.
        book=dict(t=received,lastUpdateId=i,s='BTC_USDT',l=5,bids=[['99','2']],asks=[['101','3']])
        tape.accept(dict(channel='spot.order_book',event='update',result=book),received)
        until(t)
        observed=now()
        slot=observed//100*100
        if slot!=t:
            continue
        q=tape.at(slot)
        if q is not None:
            out.put((slot,q['exchange_ms'],q['receive_ms'],observed))
    out.put(None)

def run(source):
    out=mp.Queue(maxsize=32)
    start=(now()//100+6)*100
    n=48
    sampling=mp.Process(target=capture,args=(out,start,n,source))
    sampling.start()
    consumed=[]
    wake=[]
    for i in range(n):
        target=start+i*100
        if i in (9,30):
            # Controlled additional delay at a synchronous consumer boundary.
            until(target+245)
        until(target+10)
        actual=now()//100*100
        if not wake or actual>wake[-1]:wake.append(actual)
        while True:
            try:row=out.get_nowait()
            except queue.Empty:break
            if row is not None:consumed.append(row)
    sampling.join(2)
    if sampling.exitcode!=0:raise RuntimeError('capture unavailable')
    while True:
        try:row=out.get(timeout=.1)
        except queue.Empty:break
        if row is not None:consumed.append(row)
    slots={t for t,exchange,receive,observed in consumed if exchange<=receive<=t<=observed<t+100}
    if len(consumed)!=len(slots) or not slots:raise RuntimeError('invalid capture evidence')
    print(json.dumps(dict(scheduled=n,captured=len(slots),latest_slot_valid=len(slots.intersection(wake)),
                          retained_slots=len(slots-set(wake)),
                          observed_capture_lateness_max_ms=max(r[3]-r[0] for r in consumed))))
if __name__=='__main__':run(Path(sys.argv[1]).resolve())
