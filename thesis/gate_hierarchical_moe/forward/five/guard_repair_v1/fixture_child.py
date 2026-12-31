"""Private unix handshake, synthetic feed/clock and genuine enrolled account steps."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import socket
import sqlite3
import sys
import time
from types import SimpleNamespace
import zlib

def main(base,root,release,mode):
    sys.path[:0]=[str(base/'amendment'),str(release),str(Path(__file__).resolve().parent)]
    import test_veto as fixture
    import telemetry
    telemetry.DEST=str(root/'sink')
    os.environ['INVOCATION_ID']='d'*32
    ticks=int(Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19])
    s=socket.socket(fileno=int(os.environ.pop('FIVE_CONTROL_FD')))
    s.settimeout(8);s.recv(32768)
    s.send(json.dumps(dict(pid=os.getpid(),start_ticks=ticks,binding='fixture',cutoff=100,
           panel=str(root/'panels'/'unit'/'panel.json'),folder=str(root),receipt=str(root/'receipt'),digest='fixture')).encode())
    assert json.loads(s.recv(32768))=={'ack':'fixture'}
    src=(release/'observed_loop.py' if mode=='instrumented' else base/'package/five_worker.py').read_text()
    with fixture.accounting() as (w,_,__,model,accounts,unused):
        proc=w.processor
        safety={}
        begin=proc.begin_drain
        def enter_drain():
            safety['drain']=time.monotonic_ns()
            begin()
        proc.begin_drain=enter_drain
        journal=proc.journal
        folder=journal.folder
        clock=[59900]
        stop=asyncio.Event()
        async def sleep(seconds):
            await asyncio.sleep(.001)
            if clock[0]==60100:
                (root/'exposed').touch()
                await asyncio.wait_for(stop.wait(),6)
            clock[0]+=100
        async def collect(tape,connect,halt,active,stats,notify):await halt.wait()
        async def monitor(probe,risk,health,halt,folder,lifecycle,*optional):
            health.update(allow_new=True,draining=False,alerts=[],updated_monotonic=time.monotonic())
            await halt.wait()
        async def close(reader,halt,active):
            halt.set();await reader
        def quote(t):
            price=100 if t<60200 else 115
            return dict(mid=str(price),exchange_ms=t,receive_ms=t,id=t,bid=str(price-1),ask=str(price+1),bid_size='2',ask_size='3')
        tape=SimpleNamespace(at=quote,duplicates=0,rejected=0)
        scope=dict(telemetry=telemetry,asyncio=SimpleNamespace(Event=asyncio.Event,sleep=sleep,create_task=asyncio.create_task),
                   time=time,now_ms=lambda:clock[0]+2,Tape=lambda:tape,LiveRisk=SimpleNamespace,ActiveProcessor=lambda *a:proc,
                   append_event=lambda *a:None,panel=lambda *a:None,close_reader=close,os=os,shutil=__import__('shutil'),
                   protected_reserve=lambda:20*1024**3,operational_monitor=monitor,collect=collect,
                   require=lambda ok,msg:None if ok else (_ for _ in ()).throw(ValueError(msg)))
        exec(compile(src[src.index('async def _serve('):],'fixture_loop','exec'),scope)
        async def run():
            loop=asyncio.get_running_loop()
            def parent_closed():
                assert s.recv(1)==b''
                safety['eof']=time.monotonic_ns()
                loop.remove_reader(s.fileno());stop.set()
            loop.add_reader(s.fileno(),parent_closed)
            return await scope['_serve'](journal,model,[],[],None,None,stop,0,
                             SimpleNamespace(ticks=ticks,assert_owner=lambda:True),root,'active')
        outcome=asyncio.run(run())
        with sqlite3.connect((folder/'paper.sqlite3').as_uri()+'?mode=ro&immutable=1',uri=True) as db:
            checkpoint=json.loads(zlib.decompress(db.execute("select v from meta where k='checkpoint'").fetchone()[0]))
            events=[(a,t,k,json.loads(zlib.decompress(blob))) for t,a,k,blob in db.execute('select * from events order by t,account,ordinal')]
            batches=[(t,json.loads(zlib.decompress(blob))) for t,blob in db.execute('select t,payload from decisions order by t')]
            session=db.execute('select id,final_checkpoint,clean from sessions order by rowid desc limit 1').fetchone()
        assert session[1:]==(outcome['last_timestamp_ms'],1)
        result=dict(checkpoint=checkpoint,events=events,batches=batches,clean=session[1:])
        facts=dict(safety=safety,session=session[0],pid=os.getpid(),ticks=ticks,checkpoint=session[1],status=outcome['status'],
                   entries=sum(e[3]['event']=='entry' for e in events),exits=sum(e[3]['event']=='exit' for e in events),
                   digest=hashlib.sha256(json.dumps(result,sort_keys=True).encode()).hexdigest())
        (root/'committed.json').write_text(json.dumps(facts))
    s.close()
if __name__=='__main__':main(*(Path(v).resolve() for v in sys.argv[1:4]),sys.argv[4])
