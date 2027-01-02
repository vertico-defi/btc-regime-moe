"""Isolated rehearsal on an enrolled synthetic journal using transient user services."""
import asyncio
from contextlib import closing, ExitStack
from functools import partial
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import sqlite3
import subprocess
import sys
import time
from types import SimpleNamespace
import uuid
import zlib

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0,str(BASE/"host"))
import test_cutover as fixture
import cutover as c
from unit_adapter import ctl, show
def seed():
    name=(os.environ.get('FIVE_DISPOSABLE_SEED') or (BASE/'amendment/fixture-seed.local').read_text()).strip()
    return fixture.layout(BASE/'rehearsals'/name)
STAGE = HERE/"candidate-host"
os.umask(0o077)


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, file)
    obj = importlib.util.module_from_spec(spec)
    sys.modules[name] = obj
    spec.loader.exec_module(obj)
    return obj


def get_pages(p):
    path = p.base/"pages.json"
    return tuple(json.loads(path.read_bytes())) if path.exists() else (100,10)


def prepare(p):
    old = seed()
    for path in (p.folder, p.evidence, p.legacy/"paper_state", p.base/"control"):
        path.mkdir(mode=0o700,parents=True,exist_ok=True)
    for src,dst in ((old.folder,p.folder),(old.legacy/"paper_state",p.legacy/"paper_state")):
        with closing(sqlite3.connect((src/"paper.sqlite3").as_uri()+"?mode=ro",uri=True)) as inp, closing(sqlite3.connect(dst/"paper.sqlite3")) as out:
            inp.backup(out)
        (dst/"writer.lock").touch(mode=0o600)
    for n in ("account.py","statement.py","monitor.py"):
        shutil.copyfile(old.legacy/n,p.legacy/n)
    shutil.copytree(old.evidence/"interim",p.evidence/"interim")
    shutil.copyfile(old.folder/"standby_plan.json",p.folder/"standby_plan.json")
    os.link(p.folder/"standby_plan.json",p.folder/next(old.folder.glob("standby_plan.*.tmp")).name)
    shutil.copyfile(old.folder.parent/"generation.json",p.folder.parent/"generation.json")
    (p.folder.parent/"single_writer.lock").touch(mode=0o600)
    shutil.copyfile(old.root/"space_budget.json",p.root/"space_budget.json")
    with closing(sqlite3.connect((old.base/"control/transition.sqlite3").as_uri()+"?mode=ro",uri=True)) as db:
        data = {k:json.loads(v) for k,v in db.execute("select label,data from log where label in ('window','final')")}
    def identity(name):
        st=(p.legacy/"paper_state"/name).stat()
        return [st.st_dev,st.st_ino]
    data['window']['window'].update(database=identity("paper.sqlite3"),lock=identity("writer.lock"))
    receipt=json.loads(Path(data['final']['receipt']).read_bytes())
    receipt['journal_device'],receipt['journal_inode']=identity("paper.sqlite3")
    dest=p.evidence/"fixture-identity.json"
    c.create(dest,c.canonical(receipt))
    keys=("signature_sha256","checkpoint_sha256","cutoff_ms","journal_device","journal_inode","interim_binding","source_sha256")
    data['final'].update(binding=c.digest({k:receipt[k] for k in keys}),receipt=str(dest),digest=c.sha(dest))
    now=int(time.time())
    plan=dict(scope='disposable',names=p.names,actions=c.ACTIONS,uid=os.getuid(),attempt=p.attempt,
              units={k:{} for k in p.names},issued=now-1,switch_until=now+3500,rollback_until=now+7100,
              operate_until=now+14400,sources={str(c.PILOT/'plan.json'):c.sha(c.PILOT/'plan.json')})
    c.issue_fixture(p.base/'grant.cred',plan)
    grant=c.Grant(p.base/'grant.cred',fixture=True)
    log=c.Log(p.base/'control',grant)
    for k,v in data.items():log.put(k,v)
    log.db.close()


def seed_clock(loop):
    """Accelerate only a disposable synthetic input prefix; time every subsequent live tick normally."""
    from active_processor import ActiveProcessor
    from book import Tape
    tape=Tape()
    loop.Tape=lambda:tape
    class PreparedClock(ActiveProcessor):
        def __init__(self,journal,models,mean,std):
            super().__init__(journal,models,mean,std)
            start=(time.time_ns()//60_000_000_000-30)*60000
            c.require(self.engine.last<start and self.flat(),'prefix requires a prior, flat synthetic fixture')
            t=start
            while t<=time.time_ns()//100_000_000*100:
                # Replay a fully specified synthetic fixture clock. No live source is read.
                q=dict(bid='99',ask='101',bid_size='2',ask_size='3',mid='100',exchange_ms=t,receive_ms=t,id=t)
                action,events=self.engine.tick(t,q,lambda:time.time_ns()//1_000_000,allow_new=False)
                c.require(not events and not self.engine.faulted,'unexpected bootstrap accounting')
                commit=t%60000==0 or bool(action)
                journal.record_cohort(t,q,action,events,self.engine.snapshot() if commit else None,commit)
                t+=100
            journal.flush_cohort(self.engine.snapshot())
            c.require(self.engine.clock.streak==18001 and self.flat(),'incomplete synthetic clock')
            last=t-100
            book=dict(t=last,lastUpdateId=last,s='BTC_USDT',l=5,bids=[['99','2']],asks=[['101','3']])
            tape.accept(dict(channel='spot.order_book',event='update',result=book),last)
            print('synthetic prefix ended',last,flush=True)
    loop.ActiveProcessor=PreparedClock


def measure_worker(p):
    """Time the original worker's real calls on the disposable journal filesystem."""
    import five_worker
    from active_processor import ActiveProcessor
    from production_cohort_journal import CohortJournal
    samples={'wake_ms':[],'flush_ms':[],'panel_ms':[]}
    def timed(fn,key):
        def invoke(*args,**kwargs):
            start=time.monotonic_ns()
            try:return fn(*args,**kwargs)
            finally:samples[key].append((time.monotonic_ns()-start)/1e6)
        return invoke
    old_tick=ActiveProcessor.tick
    def tick(processor,t,*args,**kwargs):
        samples['wake_ms'].append(time.time_ns()/1e6-t)
        return old_tick(processor,t,*args,**kwargs)
    ActiveProcessor.tick=tick
    CohortJournal.flush=timed(CohortJournal.flush,'flush_ms')
    five_worker.panel=timed(five_worker.panel,'panel_ms')
    def finish():
        import math,statistics
        result={}
        for key,data in samples.items():
            if data:
                result[key]=dict(n=len(data),median=statistics.median(data),
                                 p99=sorted(data)[math.ceil(.99*len(data))-1],maximum=max(data))
        (p.base/('timings-'+str(os.getpid())+'.json')).write_text(json.dumps(result))
    return finish


def service(p, policy, role):
    requested=policy
    source=BASE/'host' if requested=='original' else STAGE
    if requested=='selected':
        source=p.base/'release-live'
        digest=c.sha(source/'successor.py')
        c.require(digest in (c.sha(STAGE/'successor.py'),c.sha(BASE/'host/successor.py')),'unknown release')
        policy='bounded' if digest==c.sha(STAGE/'successor.py') else 'original'
    ready, Host = fixture.bind(p)
    import clock_guard, standby_entry, service_identity as si, successor, cold_start
    # Retired disposable unit definitions were removed after the original rehearsal.
    # Supply just their historical disabled metadata after verifying today's absence.
    real_state=si.unit_state
    absent = ctl('list-units','--all',p.names['paper'],'--plain','--no-legend').strip()
    c.require(not absent,'a disposable legacy worker exists')
    def unit_state(name):
        if name != p.names['paper']:
            return real_state(name)
        return dict(Id=name,ActiveState='inactive',SubState='dead',MainPID='0',LoadState='loaded',
                    UnitFileState='disabled',FragmentPath=str(fixture.CONFIG/name))
    si.unit_state=unit_state
    class Probe:
        def __init__(self,*args):self.previous=None
        def read(self):
            current=get_pages(p)
            pulse=self.previous is not None and current!=self.previous
            self.previous=current
            return dict(service_state='inactive',monitor_count=0,swap_pages=current,mem_available_kib=6*1024**2,
                        io_psi=(0,0),memory_psi=(0,0),warnings=[],alerts=['swap_activity'] if pulse else [])
    clock_guard.ClockProbe=standby_entry.StrictProbe=Probe
    if policy in ('bounded','original') or requested=='selected':
        sys.path.insert(0,str(source))
        for name in ('telemetry','continuity','shadow_swap','veto','guarded_loop'):
            mod=load(name,source/(name+'.py'))
            c.require(Path(mod.__file__).resolve()==source/(name+'.py'),'wrong fixture import')
        amended=load("fixture_successor",source/"successor.py")
        for key in ('STATE','FOLDER','ROOT','INTERIM','LEGACY','EVIDENCE'):
            setattr(amended,key,getattr(successor,key))
        cold=load("cold_start",source/"cold_start.py")
        if policy in ('bounded','original'):amended._serve=partial(amended._serve,counter_reader=lambda:get_pages(p))
        if policy in ('bounded','original'):
            import telemetry,guarded_loop
            telemetry.DEST=(p.base/'receiver-path').read_text() if (p.base/'receiver-path').exists() else str(p.base/'disposable-diagnostic.sock')
            if role=='worker':
                if (p.base/'public-read-only.json').exists():
                    # The prior v3 adapter verifies the real recorder PID, installed
                    # unit, database descriptor and held writer lock on this host.
                    from importlib.util import spec_from_file_location,module_from_spec
                    spec=spec_from_file_location('public_production_input',BASE/'host/continuity.py')
                    live=module_from_spec(spec);spec.loader.exec_module(live)
                    import pwd
                    class NativeUnitPath(type(Path())):
                        @classmethod
                        def home(cls):return cls(pwd.getpwuid(os.getuid()).pw_dir)
                    live.Path=NativeUnitPath
                    class ReadOnlyCapture(live.Captures):
                        async def current(self,t,previous,wall):
                            rows=await super().current(t,previous,wall)
                            return {k:(ident,dict(q,capture_entry_veto={'scope':'disposable forecast only'}) if q else None,a,n)
                                    for k,(ident,q,a,n) in rows.items()}
                    guarded_loop.Captures=ReadOnlyCapture
                else:
                    dbpath=p.base/'synthetic-capture.sqlite3'
                    wait(lambda:dbpath.exists() and dbpath.stat().st_size>0,5)
                    class FixtureCapture(guarded_loop.Captures):
                        def __init__(self):super().__init__(dbpath)
                        def owner(self):c.require(self.path.resolve()==p.base/'synthetic-capture.sqlite3','fixture capture custody')
                    guarded_loop.Captures=FixtureCapture
        if policy=='bounded' and role=='worker' and (p.base/'accelerate-prefix').exists():
            import guarded_loop
            seed_clock(guarded_loop)
        successor=amended
    grant=c.Grant(p.base/'grant.cred',fixture=True)
    class EnrolledHost(Host):
        def worker_command(self):
            return [str(c.PY),'-I','-B',str(HERE/'rehearsal.py'),str(p.base),requested,'worker']
        def frozen(self):
            c.require(not si.matching_writers(p.legacy,('monitor.py','paper')), 'fixture retirement changed')
    if role=='worker':
        finish=measure_worker(p) if policy=='original' and (p.base/'measure-timings').exists() else None
        try:successor.worker(grant,ready,lambda *a,**kw:fixture.Books())
        finally:
            if finish:finish()
    else:
        host=EnrolledHost(ready,grant)
        host.units=SimpleNamespace(names=p.names,base=fixture.CONFIG)
        log=c.Log(p.base/'control',grant)
        try:
            with c.locked(p.base/'control/controller.lock',True):
                print(successor.supervise(host,log,True),flush=True)
        finally:log.db.close()


def state(p):
    with closing(sqlite3.connect((p.folder/'paper.sqlite3').as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('begin')
        cp=json.loads(zlib.decompress(db.execute("select v from meta where k='checkpoint'").fetchone()[0]))
        session=db.execute("select id,previous_checkpoint,first_slot,final_checkpoint,clean from sessions order by rowid desc limit 1").fetchone()
        return dict(slot=cp['timestamp_ms'],session=session,cohort=cp['cohort_index'],accounts=cp['accounts'],
                    plans=db.execute('select id,digest from cohort_plans').fetchall(),
                    decisions=db.execute('select count(*) from decisions').fetchone()[0])


def launch(p,policy,limited=False):
    # Synthetic alerts exercise the attached guard. Separately check real host
    # headroom before allocating a disposable parent and model process.
    available=next(int(r.split()[1]) for r in Path('/proc/meminfo').read_text().splitlines() if r.startswith('MemAvailable:'))
    c.require(available>=4*1024**2+600*1024,'insufficient spare memory for a rehearsal')
    for kind,limits in (('memory',(5,1)),('io',(20,5))):
        values={r.split()[0]:float(r.split()[1].split('=')[1]) for r in (Path('/proc/pressure')/kind).read_text().splitlines()}
        c.require(values['some']<limits[0] and values['full']<limits[1],'real host pressure during rehearsal')
    name=p.base.name+'-'+policy+'-'+uuid.uuid4().hex[:8]+'.service'
    args=['systemd-run','--user','--unit='+name,'--service-type=exec','--property=RemainAfterExit=yes',
          '--property=Restart=no','--property=SendSIGKILL=no','--property=TimeoutStopSec=infinity',
          '--property=Nice=19','--property=IOSchedulingClass=idle','--property=UMask=0077',
          '--working-directory='+str(p.root)]
    if limited:
        args.remove('--property=Restart=no')
        args+=['--property=Restart=on-failure','--property=RestartSec=1','--property=StartLimitIntervalSec=45','--property=StartLimitBurst=1']
    for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
        args+=['--setenv='+key+'=1']
    subprocess.run(args+[str(c.PY),'-I','-B',str(HERE/'rehearsal.py'),str(p.base),policy,'parent'],check=True)
    (p.base/'units.txt').open('a').write(name+'\n')
    return name


def wait(fn, timeout):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        value=fn()
        if value:return value
        time.sleep(.15)
    raise RuntimeError('fixture observation timed out')


if __name__=='__main__':
    base=Path(sys.argv[1]).resolve();c.require(base.parent==BASE/'rehearsals' and base.name.startswith('gate-five-test-'),'disposable path')
    service(fixture.layout(base),sys.argv[2],sys.argv[3])
