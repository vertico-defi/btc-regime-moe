"""Operational feature provenance. Account prices always come from a live capture."""
import asyncio,json,os,sqlite3,time
from pathlib import Path
from features import Clock
VERSION='bounded-causal-l1-v2'
ROOT=Path(__file__).resolve().parents[1]/'operations_20270101_v2'
STORE=ROOT.parent/'operations_20270101/state'
class Captures:
    def __init__(self,path=None):
        p=path or STORE/'capture.sqlite3'
        if p.resolve()!=p or p.stat().st_uid!=os.getuid() or p.stat().st_mode&0o077:raise ValueError('capture journal identity')
        self.authenticated_stream=None;self.path=p
        self.db=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=.005)
        self.db.execute('pragma query_only=ON')
    def owner(self):
        import service_identity as si
        from cutover import PY,show,sha
        unit='gate-five-capture.service';s=show(unit);pid=int(s['MainPID'])
        expected=Path.home()/'.config/systemd/user'/unit
        if not (pid>0 and s['ActiveState']=='active' and s['SubState']=='running' and not s['DropInPaths']
                and s['NeedDaemonReload']=='no' and Path(s['FragmentPath'])==expected
                and sha(expected)==sha(ROOT/unit)):raise ValueError('capture service binding')
        ident=si.proc_identity(pid)
        if not (ident['uid']==os.getuid() and ident['cwd']==str(ROOT) and
                ident['args']==[str(PY),'-I','-B',str(ROOT/'capture.py')] and
                si.owner_is_held(STORE/'capture.lock',pid)):raise ValueError('capture writer ownership')
        want=self.path.stat();fds=Path('/proc',str(pid),'fd')
        if not any(os.path.samestat(want,f.stat()) for f in fds.iterdir() if f.exists()):
            raise ValueError('capture database fd not held')
        if show(unit)['InvocationID']!=s['InvocationID']:raise ValueError('capture incarnation changed')
    def rows(self,first,last):
        frames={}
        for t,cap,stream,epoch,raw,accepted,reconnects in self.db.execute('select * from frame where t between ? and ? order by t',(first,last)):
            if not t*10**6<=cap<(t+100)*10**6 or cap>time.time_ns():raise ValueError('noncausal capture')
            if stream!=self.authenticated_stream:
                self.owner();self.authenticated_stream=stream
            q=json.loads(raw) if raw else None
            if q is not None and not q['exchange_ms']<=q['receive_ms']<=t<=q['exchange_ms']+2000:raise ValueError('invalid capture age')
            frames[t]=((stream,epoch),q,accepted,reconnects)
        return frames
    async def current(self,t,previous,wall):
        first=t if previous is None else max(t-20000,previous+100)
        frames=self.rows(first,t)
        while t not in frames and wall()<t+40:
            await asyncio.sleep(.002);frames.update(self.rows(t,t))
        return frames
class FeatureClock:
    def __init__(self,mean,std,db,session):
        self.clock=Clock(mean,std);self.last=None;self.quote=None;self.epoch=None
        self.isolated=None
        self.db=db;self.session=session;self.frames={};self.strict=0;self.origin=None
        db.execute('create table if not exists continuity_sessions(session text primary key, version text not null, activated_ms integer not null)')
        db.execute('create table if not exists continuity_slots(session text,t integer,kind text,source_t integer,exchange_ms integer,receive_ms integer,book_id text,primary key(session,t))')
        db.execute('create table if not exists continuity_omissions(session text,t integer,previous_t integer,next_t integer,primary key(session,t))')
        db.execute('insert into continuity_sessions values(?,?,?)',(session,VERSION,time.time_ns()//1000000))
        db.commit()
    def consume(self,t,frame,execution):
        kind='missing';q=None;previous_epoch=self.epoch
        if frame is not None:
            epoch,q,_,_=frame
            if epoch!=self.epoch:self.quote=None
            self.epoch=epoch
            if q is None:self.quote=None
            else:
                self.quote=(t,q);kind='observed'
        elif self.quote is not None and t-self.quote[1]['exchange_ms']<=2000:
            q=self.quote[1];kind='carried'
        if q is None:self.quote=None
        if kind=='carried' or (kind=='observed' and execution is None):
            self.db.execute('insert into continuity_slots values(?,?,?,?,?,?,?)',(self.session,t,kind,self.quote[0],q['exchange_ms'],q['receive_ms'],str(q['id'])))
        # Only a single non-endpoint omission bounded by same-generation valid
        # observations can preserve the elapsed minute window. No quote is fed
        # at the omitted slot. Two missing slots or an invalid endpoint clear it.
        old=self.isolated
        self.isolated=None
        if (q is None and t%60000 and self.last==t-100 and self.clock.streak>0
                and self.epoch==previous_epoch and self.origin in ('observed','carried')):
            self.isolated=(t,self.epoch,tuple(self.clock.minutes),self.clock.streak)
        elif q is not None and old is not None and old[0]==t-100 and old[1]==self.epoch:
            self.clock.minutes.extend(old[2])
            self.clock.streak=min(18001,old[3]+1)
            self.db.execute('insert into continuity_omissions values(?,?,?,?)',(self.session,old[0],old[0]-100,t))
        self.last=t;self.origin=kind
        return self.clock.tick(t,q)
    def tick(self,t,execution):
        if self.last is not None and self.last<t-100:
            self.strict=0
            start=self.last+100
            if start<t-20000:
                self.quote=None;start=t-20000
            # A changed recorder generation/connection cannot vouch for a gap
            # preceding its next frame. Discard the old book across that boundary.
            for edge in sorted(self.frames):
                if edge>=start:
                    if self.frames[edge][0]!=self.epoch:self.quote=None
                    break
            for slot in range(start,t,100):
                self.consume(slot,self.frames.get(slot),None)
        self.strict=min(18001,self.strict+1) if execution is not None else 0
        row=self.consume(t,self.frames.get(t),execution)
        self.frames.clear()
        if row is not None:
            # The frozen model consumes the original schema. Provenance is added
            # to the journal action after inference in Worker._tick.
            self.strict_eligible=self.strict==18001
        return row
