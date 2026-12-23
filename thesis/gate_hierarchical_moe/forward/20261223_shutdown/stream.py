"""Causal receive-time book sampling, one shared decision clock, independent accounts."""
from collections import deque
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import math
import time
from account import Account
from frozen import call, features

def now_ms():
    return time.time_ns()//1_000_000

def iso(t):
    return datetime.fromtimestamp(t/1000,timezone.utc).isoformat(timespec="milliseconds")

WARM=18001
def parse_book(msg,recv):
    """Only Gate public 5-level full snapshots. Never use a partial edit as a snapshot."""
    if msg.get("error"):
        raise ValueError("Gate returned a subscription error")
    if msg.get("channel")!="spot.order_book" or msg.get("event")!="update":
        return None
    d=msg["result"]
    if d["s"]!="BTC_USDT" or str(d["l"])!="5":
        raise ValueError("Unexpected market")
    stamp=d["t"]
    uid=d["lastUpdateId"]
    if type(stamp)!=int or type(uid)!=int or stamp<=0 or uid<0:
        raise ValueError("Bad event time or book ID")
    def side(x):
        if not isinstance(x,list) or not 1<=len(x)<=5:
            raise ValueError("missing side")
        nums=[]
        for row in x:
            if len(row)!=2:
                raise ValueError("bad level")
            p,q=map(lambda d:Decimal(str(d)),row)
            if not all(i.is_finite() and 0<i<Decimal('1e15') for i in [p,q]):
                raise ValueError("bad price/size")
            nums.append(p)
        return nums
    try:
        bb,aa=side(d["bids"]),side(d["asks"])
    except (InvalidOperation,TypeError) as ex:
        raise ValueError("malformed level") from ex
    bid,ask=bb[0],aa[0]
    if bid>=ask or bid!=max(bb) or ask!=min(aa):
        raise ValueError("crossed or unsorted book")
    return dict(bid=str(bid),ask=str(ask),mid=str((bid+ask)/2),t=stamp,recv=recv,id=uid)

class Tape:
    """One event loop writes and samples. No backfill on late arrivals."""
    def __init__(self):
        self.queue=deque()
        self.last=None
        self.last_key=None
        self.received=self.reconnects=self.rejected=0
        self.note="CONNECTING"
    def invalidate(self,t,why):
        self.queue.clear()
        self.last=self.last_key=None
        self.queue.append((t,None))
        self.note=why
    def accept(self,msg,recv):
        quote=parse_book(msg,recv)
        if not quote:
            return
        self.received+=1
        key=(quote["t"],quote["id"])
        if self.last_key is not None:
            if key==self.last_key:
                return
            if key[0]<self.last_key[0] or key[1]<self.last_key[1]:
                self.rejected+=1
                return
        if key[0]>recv or recv-key[0]>2000:
            self.rejected+=1
            self.invalidate(recv,"CLOCK SKEW" if key[0]>recv else "DELAYED FEED")
            return
        self.last_key=key
        self.queue.append((recv,quote))
        self.note="CONNECTED"
    def at(self,t):
        while self.queue and self.queue[0][0]<=t:
            self.last=self.queue.popleft()[1]
        q=self.last
        if q and q["t"]<=q["recv"]<=t and t-q["t"]<=2000:
            return q
        return None

class Engine:
    """The history buffer is intentionally rebuilt on every service restart."""
    def __init__(self,models,start=10000,restored=None,mode="PAPER"):
        self.mode=mode
        self.models=models
        self.arms=tuple(models.arms) if models else ()
        self.seeds=tuple(models.seeds) if models else ()
        self.accounts={f"{a}.{s}":Account(start) for a in self.arms for s in self.seeds}
        self.missed=0
        self.last=None
        if restored:
            if set(restored['accounts'])!=set(self.accounts):
                raise ValueError("Account identity mismatch")
            self.accounts={k:Account.from_dict(v) for k,v in restored["accounts"].items()}
            self.last=restored['t']
            self.missed=restored['missed']
            for acc in self.accounts.values():
                if acc.last_ms!=self.last and not acc.halted:
                    raise ValueError("Account out of sync")
        self.events=deque(maxlen=6)
        self.streak=0
        self.minutes=deque(maxlen=31)
        self.f=self.decision=None
        self.pred={}
        self.status="WARMUP"
        self.q=None

    def persist(self):
        return dict(t=self.last,missed=self.missed,accounts={k:a.to_dict() for k,a in self.accounts.items()})

    def tick(self,t,q,wall=None):
        if t%100 or (self.last is not None and t<=self.last):
            raise ValueError("non-monotone slot")
        if q and not (q['t']<=q['recv']<=t and t-q['t']<=2000):
            raise ValueError("quote was unavailable at this slot")
        mid=None if not q else q["mid"]
        if self.last is not None and t-self.last>100:
            self.missed+=(t-self.last)//100-1
            self.streak=0
        self.last=t
        self.q=q
        if not mid:
            self.streak=0
            self.missed+=1
        if self.streak==0:
            self.minutes.clear()
            self.f=self.decision=None
            self.pred={}
        if mid:
            self.streak=min(self.streak+1,WARM)
        previous=self.status
        self.status="DATA GAP" if not mid else ("WARMUP" if self.streak<WARM else "READY")
        if self.status=="READY" and previous=="LATE - NO ENTRY" and t%60000:
            self.status=previous
        if mid and t%60000==0:
            self.minutes.append(float(mid))
        act=None
        if self.streak==WARM and t%60000==0:
            if len(self.minutes)!=31:
                raise ValueError("incomplete endpoint clock")
            self.f=features(self.minutes)
            self.decision=t
            self.pred={}
            for seed in self.seeds:
                b,cut,h,results=self.models.predict(self.f,seed)
                for arm in self.arms:
                    data=results[arm]
                    p=data["p"]
                    signal,reason=call(b,p,cut)
                    key=f"{arm}.{seed}"
                    self.pred[key]=dict(**data,b=b,cut=cut,call=signal,reason=reason,h=h,
                                        up=b*p,down=b*(1-p),neither=1-b)
            ended=wall() if wall else t
            live_ok=t<=ended<t+100
            if not live_ok:
                self.status="LATE - NO ENTRY"
            act=dict(t=t,finished_ms=ended,on_time=live_ok,features=self.f,forecasts=self.pred)
        events=[]
        for k,acc in self.accounts.items():
            if acc.halted:
                continue
            signal=self.pred[k]["call"] if act and act["on_time"] else None
            for event in acc.step(t,mid,signal):
                events.append(dict(key=k,**event))
                info=event.get("action") or event.get("reason") or event["event"]
                self.events.append(f"{iso(event['t'])[11:23]} {k} {info}")
        return act,events

    def view(self,tape):
        return dict(t=self.last,mode=self.mode,status=self.status if self.q else tape.note+" / NO VALID BOOK",
                    received=tape.received,reconnects=tape.reconnects,missed=self.missed,
                    rejected=tape.rejected,streak=self.streak,quote=self.q,decision_ms=self.decision,
                    features=self.f,arms=self.arms,seeds=self.seeds,forecasts=self.pred,
                    events=list(self.events),accounts={k:a.snapshot(self.q["mid"] if self.q else None)
                                                    for k,a in self.accounts.items()})

class DemoModels:
    """Scripted values for exercising the interface and accounts, never a trained forecast."""
    arms=("F","A","N","S","Nj","Aj")
    seeds=(42,43,44)
    def predict(self,f,seed):
        p=[.64,.52,.70,.38]
        h=[.12,.54,-.22,f["I"],f["D"]]
        results={}
        for arm,w in zip(self.arms,([.25]*4,[.15,.18,.49,.18],[.16,.11,.68,.05],
                                   None,[.15,.10,.10,.65],[.02,.04,.04,.90])):
            results[arm]=dict(p=sum(x*y for x,y in zip(p,w)) if w else .56,weights=w,experts=p if w else None)
        return .184,.07649,h,results

