"""Synthetic public-format input and isolated WAL accounting. No exchange client."""
import argparse
import hashlib
import json
import multiprocessing as mp
import os
from pathlib import Path
import queue
import resource
import select
import sqlite3
import sys
import time
import uuid

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from host_health import Health,Watch
MS=1_000_000
CFG=json.loads((HERE/'config.json').read_text())
COUNT=CFG['duration_minutes']*60000//CFG['slot_ms']
STALL={int(k):v for k,v in CFG['pauses_ms'].items()}
assert CFG['slot_ms']==100 and CFG['warmup_slots']==18001 and CFG['account_start_usdt']==10000
SEED=CFG['seed']
ROSTER=('VOL','NET','FIX','GATE','REG')
def ns():return time.time_ns()
def wall():return ns()//MS
def wait_until(stamp):
    while True:
        seconds=(stamp-ns())/1e9
        if seconds<=0:return
        time.sleep(seconds)

def bind(project):
    five=project/'experiments/gate_moe_forward_five/src'
    expanded=project/'experiments/gate_moe_forward_expanded/src'
    sys.path[:0]=[str(five),str(expanded)]
    # Pin the five-account modules before the frozen loader adjusts sys.path.
    import cohort_engine,cohort_journal,journal,account,cohort_loop,production_recovery
    import five_models,live_risk,book
    return five_models

def message(i,exchange):
    from math import sin,cos
    cents=5_000_000+round(7900*sin((i+SEED)/502)+2300*cos((i+SEED)/137))
    return dict(channel='spot.order_book',event='update',
                result=dict(t=exchange,lastUpdateId=i+1,s='BTC_USDT',l=5,
                            bids=[[f'{cents/100:.2f}',str(2+(i+SEED)%7)]],
                            asks=[[f'{(cents+20)/100:.2f}',str(1+(i+SEED)%11)]]))

def usage():
    r=resource.getrusage(resource.RUSAGE_SELF)
    return dict(cpu_s=r.ru_utime+r.ru_stime,peak_rss_kib=r.ru_maxrss)
def dump(path,obj):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj,sort_keys=True,allow_nan=False))
    os.replace(tmp,path)

def source(conn,start,stop,folder,count):
    baseline=usage()
    try:
        with (folder/'source.jsonl').open('x') as out:
            for i in range(count):
                wait_until((start+i*100-CFG['source_lead_ms'])*MS)
                if stop.is_set():break
                emitted=ns()
                exchange=emitted//MS
                packet=message(i,exchange)
                conn.send((i,emitted,packet))
                print(json.dumps([i,emitted]),file=out)
    finally:
        conn.close()
        u=usage();u['cpu_s']-=baseline['cpu_s']
        dump(folder/'source_usage.json',u)

def capture(conn,start,count,stop,folder,generation):
    from book import Tape
    tape=Tape()
    target=start
    expected=0
    with (folder/'receipts.jsonl').open('x') as log:
        while target<start+count*100 and not stop.is_set():
            if wall()<target:
                if expected==count:
                    wait_until(target*MS)
                    continue
                if conn.poll(min(.1,max(0,(target*MS-ns())/1e9))):
                    try:i,emitted,packet=conn.recv()
                    except EOFError:raise RuntimeError('synthetic source closed unexpectedly')
                    receipt=ns()
                    if i!=expected or receipt<emitted:raise RuntimeError('source sequence or wall regression')
                    expected+=1
                    tape.accept(packet,(receipt+MS-1)//MS)
                    print(json.dumps([i,receipt]),file=log)
                continue
            observed=ns()
            slot=observed//(100*MS)*100
            if slot<target:raise RuntimeError('capture clock regressed')
            if slot>=start+count*100:break
            quote=tape.at(slot)
            finished=ns()
            if finished<(slot+100)*MS:
                yield (generation,(slot-start)//100,slot,finished,quote)
            target=slot+100

def offer(fifo,item):
    try:fifo.put_nowait(item)
    except queue.Full:return False
    return True

def recorder(conn,start,count,stop,folder,generation,fifo,ack):
    baseline=usage()
    try:
        with (folder/'producer.jsonl').open('x') as log:
            for frame in capture(conn,start,count,stop,folder,generation):
                ok=offer(fifo,frame)
                print(json.dumps([frame[1],frame[3],ok,fifo.qsize(),ack.value,ns()]),file=log)
    finally:
        conn.close()
        if stop.is_set():fifo.cancel_join_thread()
        u=usage();u['cpu_s']-=baseline['cpu_s']
        dump(folder/'recorder_usage.json',u)

class Writer:
    def __init__(self,root,folder,generation,start,models,clock=ns):
        from account import Account
        from cohort_engine import CohortEngine
        from cohort_journal import CohortJournal
        import journal
        from production_recovery import restore
        assert root.name=='fixture' and folder.parent==root/'tmp/synthetic' and root.resolve()==root
        journal.ROOT=root  # process-local fixture namespace for the audited synthetic journal
        self.j=CohortJournal(folder,dict(generation=generation,roster=ROSTER),'synthetic')
        self.gen,self.start,self.clock=generation,start,clock
        self.e=CohortEngine(models,*models.reference.head[42][:2],restored=self.j.restored_cohorts)
        self.j.db.execute('create table if not exists captures(seq integer primary key,t integer unique,at_ns integer,digest text)')
        if self.j.last is None:
            self.e.cohorts={'five':dict(roster=ROSTER,t0=start,accounts={k:Account() for k in ROSTER})}
        else:restore(self.e,self.j,*models.reference.head[42][:2])
        self.j.start_session()
        outer=self
        class ExecutionAccount(Account):
            def step(self,t,mid,signal=None):
                actual=outer.clock()
                outer.execution.append(actual)
                if not t*MS<=actual<(t+100)*MS:
                    return super().step(t,None,None)
                if self.pending_side and not outer.allowed:
                    cancel=[]
                    self._missing(t,cancel)
                    return cancel+super().step(t,mid,None)
                return super().step(t,mid,signal if outer.allowed else None)
        accounts=self.e.cohorts['five']['accounts']
        for k,a in accounts.items():accounts[k]=ExecutionAccount.from_dict(a.to_dict())
        self.ack=self.j.last
        self.timings=[]
        self.infer_ns=None
        infer=models.infer
        class Timed:
            def infer(_,row):
                begin=time.perf_counter_ns()
                try:return infer(row)
                finally:outer.infer_ns=time.perf_counter_ns()-begin
        self.e.models=Timed()
        self.old_flush=self.j.flush
        def flush(state):
            begin=time.perf_counter_ns()
            self.old_flush(state)
            self.commit_ns=time.perf_counter_ns()-begin
            self.committed_utc=ns()
        self.j.flush=flush

    def accept(self,frame,risk,after_commit=None):
        from cohort_loop import panel
        generation,seq,t,cap,q=frame
        received=self.clock()
        if generation!=self.gen or seq<0 or t!=self.start+seq*100 or not t*MS<=cap<(t+100)*MS or cap>received:
            raise ValueError('frame generation, sequence or capture time')
        if q and not q['exchange_ms']<=q['receive_ms']<=t:raise ValueError('future book')
        digest=hashlib.sha256(json.dumps(frame,separators=(',',':'),sort_keys=True).encode()).hexdigest()
        if self.e.last is not None and t<=self.e.last:
            row=self.j.db.execute('select digest from captures where seq=?',(seq,)).fetchone()
            if self.ack is not None and t<=self.ack and row==(digest,):return 'already_committed'
            raise ValueError('unexpected duplicate or regression')
        self.j.db.execute('insert into captures values(?,?,?,?)',(seq,t,cap,digest))
        self.allowed=risk
        self.execution=[]
        self.infer_ns=self.commit_ns=None
        self.committed_utc=self.finish_ns=None
        def finish_clock():
            self.finish_ns=self.clock()
            return self.finish_ns//MS
        a,events=self.e.tick(t,q,finish_clock,allow_new=risk)
        if self.e.faulted:raise RuntimeError('frozen processor fault')
        flush=bool(a or events or t%500==0)
        self.j.record_cohort(t,q,a,events,self.e.snapshot() if flush else None,flush)
        if flush:
            if after_commit:after_commit()
            self.ack=t
        panel_ns=None
        if t%500==0:
            begin=time.perf_counter_ns()
            panel(self.j.folder,dict(scope='SYNTHETIC',writer_pid=os.getpid(),running=True,last_slot_ms=t,
                                     decisions=self.e.decisions,missed=self.e.missed,
                                     cohorts={'five':dict(t0=self.start,accounts=5)},risk=dict(allow_new=risk)))
            panel_ns=time.perf_counter_ns()-begin
        return [seq,cap,received,self.infer_ns,self.commit_ns,panel_ns,self.execution,
                a['finished_ms'] if a else None,risk,self.finish_ns,self.committed_utc]

    def close(self,normal):
        if normal:
            if self.j.db.in_transaction:self.j.flush_cohort(self.e.snapshot())
            self.j.end_session(True)
        self.j.close()

def run(project,workspace,arm):
    from live_risk import LiveRisk
    from five_models import load
    cfg=json.loads((workspace/'config.json').read_text())
    folder=workspace/'private'/arm
    folder.mkdir(mode=0o700,exist_ok=False)
    root=folder/'fixture'
    health=Health(project,cfg['required_free_bytes']+cfg['additional_budget_bytes'])
    health.budget_root=workspace,cfg['additional_budget_bytes']
    watch=Watch(health,folder/'health.jsonl')
    ctx=mp.get_context('fork')
    children=[]
    stop=ctx.Event()
    writer=None
    status='interrupted'
    processed=0
    try:
        watch.check()
        models=load()
        from verify import settings
        dump(folder/'runtime.json',settings())
        watch.check()
        risk=LiveRisk()
        start=(wall()//60000+1)*60000
        if start-wall()<6000:start+=60000
        gen=uuid.uuid4().hex
        writer=Writer(root,root/'tmp/synthetic'/arm,gen,start,models)
        meta=dict(arm=arm,start=start,end=start+COUNT*100,generation=gen,config_sha256=hashlib.sha256((workspace/'config.json').read_bytes()).hexdigest())
        dump(folder/'run.json',meta)
        rx,tx=ctx.Pipe(duplex=False)
        emitter=ctx.Process(target=source,args=(tx,start,stop,folder,COUNT))
        fifo=ctx.Queue(CFG['fifo_slots'])
        ack=ctx.Value('q',-1)
        if arm=='D':
            prod=ctx.Process(target=recorder,args=(rx,start,COUNT,stop,folder,gen,fifo,ack))
            prod.start();children.append(prod)
        emitter.start();children.append(emitter)
        tx.close()
        if arm=='D':rx.close()
        begin=usage()
        next_risk=0
        ready=False
        # The source sends only after start-55 ms. Stay responsive to the host guard while waiting.
        while wall()<start-200:
            watch.check()
            if time.monotonic()>=next_risk:
                ready=risk.update(time.monotonic(),{'alerts':[],'warnings':[]},(0,0))['allow_new']
                next_risk=time.monotonic()+2
            time.sleep(.04)
        frames=capture(rx,start,COUNT,stop,folder,gen) if arm=='A' else None
        with (folder/'timings.jsonl').open('x') as log,(folder/'stalls.jsonl').open('x',buffering=1) as delays:
            while True:
                watch.check()
                if (folder/'stop-request').exists():raise RuntimeError('supervisor guard stop')
                if emitter.exitcode not in (0,None):raise RuntimeError('source failed')
                if time.monotonic()>=next_risk:
                    ready=risk.update(time.monotonic(),{'alerts':[],'warnings':[]},(0,0))['allow_new']
                    next_risk=time.monotonic()+2
                if arm=='A':
                    frame=next(frames,None)
                    if frame is None:break
                else:
                    try:frame=fifo.get(timeout=.15)
                    except queue.Empty:
                        if not prod.is_alive():
                            if prod.exitcode!=0 or wall()<meta['end']-100:raise RuntimeError('recorder failed')
                            break
                        continue
                seq=frame[1]
                row=writer.accept(frame,ready)
                if writer.ack is not None:ack.value=(writer.ack-start)//100
                if not isinstance(row,list):raise RuntimeError('duplicate dispatch')
                print(json.dumps(row,separators=(',',':')),file=log)
                processed+=1
                if seq in STALL:
                    before=ns();mono=time.monotonic_ns();time.sleep(STALL[seq]/1000)
                    print(json.dumps([seq,before,ns(),time.monotonic_ns()-mono]),file=delays)
                if seq%100==0 or seq in STALL:
                    dump(folder/'progress.json',dict(arm=arm,scheduled=COUNT,processed=processed,seq=seq,
                         eligible=writer.e.decisions,streak=writer.e.clock.streak,utc_ms=wall()))
        for proc in children:
            proc.join(3)
            if proc.exitcode!=0:raise RuntimeError('child exit not confirmed')
        watch.check()
        wait_until(meta['end']*MS)
        status='complete'
    except BaseException as e:
        dump(folder/'failure.json',dict(error=repr(e),utc_ms=wall()))
        raise
    finally:
        stop.set()
        watch.close()
        if writer:
            writer.close(status=='complete')
            if status=='complete':
                dump(folder/'final-ack.json',dict(seq=(writer.j.last-start)//100,seen_ns=ns()))
        for proc in children:proc.join(2)
        dump(folder/'outcome.json',dict(status=status,processed=processed,usage=usage(),utc_ms=wall()))

if __name__=='__main__':
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    parser.add_argument('project',type=Path)
    parser.add_argument('workspace',type=Path)
    parser.add_argument('arm',choices=['A','D'])
    args=parser.parse_args()
    bind(args.project.resolve())
    run(args.project.resolve(),args.workspace.resolve(),args.arm)
