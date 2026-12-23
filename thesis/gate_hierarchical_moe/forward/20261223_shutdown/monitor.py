#!/usr/bin/env python3
"""Forward BTC/USDT experiment. Only public data and simulated accounts."""
import argparse
import asyncio
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import signal
import sqlite3
import sys
import time

from frozen import Frozen
from panel import render
from stream import DemoModels, Engine, Tape, iso, now_ms, WARM

URL = "wss://api.gateio.ws/ws/v4/"
SUB = dict(channel="spot.order_book",event="subscribe",payload=["BTC_USDT","5","100ms"])

def dump(x):
    return json.dumps(x,separators=(',',':'),sort_keys=True,allow_nan=False)

def atomic(path,x):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(dump(x)+"\n")
    os.replace(tmp,path)

def fingerprint(models,mode,start):
    code={i:hashlib.sha256(Path(__file__).with_name(i+'.py').read_bytes()).hexdigest()
          for i in ('monitor','account','stream','experts','frozen')}
    return dict(code=code,start=start,schema=1,feed=URL,subscription=SUB,mode=mode,
                ids=models.ids if models else None,arms=models.arms if models else (),
                seeds=models.seeds if models else (),price="midpoint",fees=0)

class Journal:
    """Single writer. Grid, actions and checkpoint commit as one unit."""
    def __init__(self,folder,signature):
        folder=Path(folder)
        folder.mkdir(parents=True,exist_ok=True)
        self.folder=folder
        self.lock=(folder/'writer.lock').open("a+")
        try:
            fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            self.lock.close()
            raise RuntimeError("another worker already owns this directory")
        self.db=sqlite3.connect(folder/"paper.sqlite3",timeout=10)
        try:
            self.db.executescript("""
            PRAGMA journal_mode=WAL;
            PRAGMA synchronous=FULL;
            CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS grid(t INTEGER PRIMARY KEY, exchange_ms INTEGER, receive_ms INTEGER,
                book_id TEXT, bid TEXT, ask TEXT);
            CREATE TABLE IF NOT EXISTS minutes(t INTEGER PRIMARY KEY, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS events(t INTEGER, account TEXT, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS sessions(t INTEGER, pid INTEGER, event TEXT);
            """)
            old=self.get('signature')
            if old is not None and old!=dump(signature):
                raise ValueError("configuration or code changed, use a distinct run directory")
            if old is None:
                self.set('signature',dump(signature))
                self.set('started_utc',iso(now_ms()))
            self.restored=json.loads(self.get('checkpoint') or 'null')
            last=self.db.execute('SELECT max(t) FROM grid').fetchone()[0]
            if last!=(self.restored or {}).get('t'):
                raise ValueError('grid and checkpoint do not agree')
            self.db.execute('INSERT INTO sessions VALUES(?,?,?)',(now_ms(),os.getpid(),"start"))
            self.db.commit()
            atomic(folder/"manifest.json",dict(signature=signature,started_utc=self.get('started_utc')))
        except BaseException:
            self.close()
            raise
        self.panel=None
    def get(self,k):
        row=self.db.execute("SELECT v FROM meta WHERE k=?",(k,)).fetchone()
        return row[0] if row else None
    def set(self,k,v):
        self.db.execute("INSERT OR REPLACE INTO meta VALUES (?,?)",(k,v))
    def record(self,engine,tape,act,events,force=False):
        q=engine.q or {}
        t=engine.last
        self.db.execute('INSERT INTO grid VALUES(?,?,?,?,?,?)',
            (t,q.get("t"),q.get("recv"),str(q["id"]) if q else None,q.get("bid"),q.get("ask")))
        for event in events:
            self.db.execute('INSERT INTO events VALUES(?,?,?)',(event["t"],event["key"],dump(event)))
        if act:
            self.db.execute('INSERT INTO minutes VALUES (?,?)',(t,dump(act)))
            if engine.arms and act['on_time'] and self.get('first_decision_utc') is None:
                self.set("first_decision_utc",iso(t))
        if force or events or act or t%500==0 or self.panel is None:
            self.flush(engine,tape)
    def flush(self,engine,tape,stopped=False):
        self.set('checkpoint',dump(engine.persist()))
        self.panel=dict(**engine.view(tape),writer_pid=os.getpid(),running=not stopped,
                        first_decision_utc=self.get('first_decision_utc'))
        if stopped:
            self.db.execute('INSERT INTO sessions VALUES(?,?,?)',(now_ms(),os.getpid(),"stop"))
        self.db.commit()
        atomic(self.folder/'panel.json',self.panel)
    def close(self):
        try:
            self.db.close()
        finally:
            self.lock.close()

async def collect(tape,connect,stop,active):
    delay=1
    while not stop.is_set():
        try:
            async with connect(URL,open_timeout=15,close_timeout=3,ping_interval=15,
                               ping_timeout=15,max_queue=128) as ws:
                active['socket']=ws
                if stop.is_set():
                    return
                await ws.send(dump(dict(**SUB,time=int(time.time()))))
                while not stop.is_set():
                    async with asyncio.timeout(6):
                        raw=await ws.recv()
                    if stop.is_set():
                        return
                    recv=(time.time_ns()+999999)//1000000
                    try:
                        msg=json.loads(raw)
                        if not isinstance(msg,dict):
                            raise ValueError("bad message")
                        tape.accept(msg,recv)
                        if tape.note=="CONNECTED":
                            delay=1
                    except (KeyError,ValueError,TypeError,AttributeError,ArithmeticError):
                        tape.rejected+=1
                        raise
        except asyncio.CancelledError:
            raise
        except Exception as e:
            if stop.is_set():
                return
            tape.reconnects+=1
            tape.invalidate(now_ms(),"RECONNECT "+type(e).__name__)
            print(iso(now_ms()),tape.note,"retry in",delay,flush=True)
            await asyncio.sleep(delay)
            delay=min(delay*2,30)
        finally:
            active.clear()

async def close_reader(task,stop,active,grace=6):
    """Release our own WebSocket, including a peer that stalls at close."""
    stop.set()
    task.cancel()
    done,_=await asyncio.wait({task},timeout=grace)
    if not done:
        transport=getattr(active.get('socket'),'transport',None)
        if transport is not None:
            transport.abort()
        task.cancel()
        done,_=await asyncio.wait({task},timeout=grace)
        if not done:
            raise RuntimeError("public reader shutdown timed out")
    if not task.cancelled():
        task.result()

async def run(a,models,checks):
    from websockets.asyncio.client import connect
    mode="PAPER" if models else "FEED ONLY"
    tape=Tape()
    stop=asyncio.Event()
    loop=asyncio.get_running_loop()
    for sig in (signal.SIGTERM,signal.SIGINT):
        loop.add_signal_handler(sig,stop.set)
    journal=Journal(a.dir,fingerprint(models,mode,a.start))
    task=None
    active={}
    normal=False
    try:
        if models:
            atomic(a.dir/'parity.json',checks)
        eng=Engine(models,start=a.start,restored=journal.restored,mode=mode)
        task=asyncio.create_task(collect(tape,connect,stop,active))
        target=(now_ms()//100+1)*100
        if eng.last is not None and target<=eng.last:
            raise RuntimeError("check system clock before restart")
        until=time.monotonic()+a.seconds if a.seconds else math.inf
        print(iso(now_ms()),mode,"pid",os.getpid(),"accounts",len(eng.accounts),"state",a.dir,flush=True)
        laststatus=None
        while not stop.is_set() and time.monotonic()<until:
            await asyncio.sleep(max(0,(target-now_ms())/1000))
            if stop.is_set():
                break
            if task.done():
                task.result()
                raise RuntimeError("feed worker stopped")
            t=now_ms()//100*100
            if t<target-100:
                raise RuntimeError("system clock regressed")
            if t<target:
                continue
            act,events=eng.tick(t,tape.at(t),wall=now_ms)
            journal.record(eng,tape,act,events)
            if eng.status!=laststatus or t%60000==0 or events:
                print(iso(t),eng.status,eng.streak,'messages',tape.received,
                      'missing',eng.missed,'events',len(events),'decision',bool(act),flush=True)
                laststatus=eng.status
            target=t+100
        normal=True
    finally:
        try:
            if task is not None:
                await close_reader(task,stop,active)
            if normal and eng.last is not None:
                journal.flush(eng,tape,stopped=True)
        finally:
            journal.close()
    if a.seconds and not tape.received-tape.rejected>0:
        raise RuntimeError("no valid public feed observed")
    return ("messages",tape.received,"rejected",tape.rejected,
            "reconnects",tape.reconnects,"valid streak",eng.streak,"missed",eng.missed)

def worker(a,models,checks):
    result=asyncio.run(run(a,models,checks))
    print(iso(now_ms()),"STOPPED",*result,flush=True)


def demonstration():
    eng=Engine(DemoModels(),mode="DEMO (SYNTHETIC)")
    tape=Tape()
    end=1704067200000
    for i in range(WARM+21):
        t=end+(i-WARM+1)*100
        x=65000+75*math.sin(i/1520)+24*math.cos(i/460)+i/500
        p=round(x+max(i-WARM,0)*2.5,2)
        q=dict(t=t-180,recv=t-20,bid=f'{p-.01:.2f}',ask=f'{p+.01:.2f}',mid=f'{p:.2f}',id=i)
        tape.received+=1
        eng.tick(t,q)
    return eng.view(tape)

def frame(a,state):
    width=a.width or max(1,shutil.get_terminal_size((113,25)).columns-1)
    return render(state,a.seed,a.focus,width,color=sys.stdout.isatty() and not a.plain and "NO_COLOR" not in os.environ)

def watch(a):
    interactive=sys.stdout.isatty() and not a.once and not a.plain
    try:
        if interactive:
            print("\x1b[?1049h\x1b[?25l",end='',flush=True)
        while True:
            path=a.dir/"panel.json"
            if path.exists():
                state=json.loads(path.read_text())
                age=now_ms()-state['t']
                if not state['running'] or age>3000 or age<0:
                    warning="STOPPED" if not state['running'] else "STALE WORKER"
                    state["status"]=warning+" / HISTORICAL SNAPSHOT ONLY"
                body=frame(a,state)
            else:
                body=f"Waiting for {path}"
            if interactive:
                body="\x1b[H"+"\n".join(line+'\x1b[K' for line in body.splitlines())+'\x1b[J'
            print(body,end="" if interactive else "\n",flush=True)
            if a.once or not interactive:
                break
            time.sleep(.5)
    except KeyboardInterrupt:
        pass
    finally:
        if interactive:
            print("\x1b[?25h\x1b[?1049l",end='',flush=True)

def main():
    os.umask(0o077)
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command",choices=["demo","check","feed","paper","view"])
    ap.add_argument("--root",type=Path,default=Path.home()/"TradingUni",help="local TradingUni directory")
    ap.add_argument("--dir",type=Path,help="state path, defaults to paper_state or feed_state under this script")
    ap.add_argument("--seconds",type=int,default=0,help="worker limit, 0 runs until stopped")
    ap.add_argument("--start",type=float,default=10000.,help="simulated USDT per account")
    ap.add_argument("--phase3a-only",action='store_true',help="omit Phase 3B in a separate run")
    ap.add_argument("--seed",type=int,choices=(42,43,44),default=42,help="display only")
    ap.add_argument("--focus",choices=("F","A","N","S","Nj","Aj"),default="N",help="display only")
    ap.add_argument("--width",type=int)
    ap.add_argument("--plain",action="store_true",help="print one frame without color")
    ap.add_argument("--once",action="store_true",help="print one frame")
    a=ap.parse_args()
    if a.seconds<0 or a.start<=0 or not math.isfinite(a.start):
        ap.error("invalid duration or balance")
    if a.dir is None:
        a.dir=Path(__file__).resolve().parent/('feed_state' if a.command=='feed' else 'paper_state')
    if a.command=="view":
        watch(a)
    elif a.command=="demo":
        print(frame(a,demonstration()))
    elif a.command=="feed":
        worker(a,None,None)
    else:
        models=Frozen(a.root,with_joint=not a.phase3a_only)
        checks=models.check()
        print("DEVELOPMENT PARITY PASSED",dump(checks),flush=True)
        if a.command=='paper':
            worker(a,models,checks)
if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,RuntimeError,ImportError,KeyError,sqlite3.Error) as e:
        sys.exit(f"FAILED / {type(e).__name__} / {e}")

