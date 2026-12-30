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
    name=(os.environ.get('FIVE_DISPOSABLE_SEED') or (HERE/'fixture-seed.local').read_text()).strip()
    return fixture.layout(BASE/'rehearsals'/name)
STAGE = HERE/"staged"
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
    source=STAGE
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
    if policy=='bounded' or requested=='selected':
        sys.path.insert(0,str(source))
        amended=load("fixture_successor",source/"successor.py")
        for key in ('STATE','FOLDER','ROOT','INTERIM','LEGACY','EVIDENCE'):
            setattr(amended,key,getattr(successor,key))
        cold=load("cold_start",source/"cold_start.py")
        if policy=='bounded':amended._serve=partial(amended._serve,counter_reader=lambda:get_pages(p))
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


def launch(p,policy):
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


def exercise(policy, long_run=False, accelerated=False, timings=False, hard=False):
    base=BASE/'rehearsals'/('gate-five-test-'+uuid.uuid4().hex)
    base.mkdir(mode=0o700)
    p=fixture.layout(base)
    prepare(p)
    if timings:(base/'measure-timings').touch()
    if accelerated:(base/'accelerate-prefix').touch()
    before=state(p)
    name=launch(p,policy)
    print(base,name,flush=True)
    def running():
        info=show(name)
        c.require(info['SubState'] not in ('failed','exited','dead'),'fixture stopped: '+name)
        panels=sorted(p.folder.glob('panels/*/panel.json'),key=lambda f:f.stat().st_mtime)
        return panels and json.loads(panels[-1].read_bytes()).get('accepted_messages',0)>35
    try:
        wait(running,90)
        current=state(p)
        initial=current['slot']
        c.require(current['cohort']==before['cohort'] and current['plans']==before['plans'], 'changed enrollment')
        if long_run:
            def measured_two():
                info=show(name)
                c.require(info['SubState']=='running','fixture stopped before real-time inference')
                return state(p)['decisions']>=current['decisions']+2
            wait(measured_two,3300 if not accelerated else 255)
            wait(lambda:56.2 <= time.time()%60 <= 57.2,62)
            initial=state(p)['slot']
        if timings:time.sleep(62)
        scenario=((100,11),) if hard else ((108,10),(108,11))
        for pages in scenario:
            tmp=base/'page-update'
            tmp.write_text(json.dumps(pages))
            tmp.replace(base/'pages.json')
            if policy=='original' or pages[1]>10:
                wait(lambda:show(name)['SubState']=='failed',35)
                break
            time.sleep(14)
            c.require(running() and state(p)['slot']>=initial+12000,'isolated pulse interrupted collection')
        end=state(p)
        with closing(sqlite3.connect((p.base/'control/transition.sqlite3').as_uri()+'?mode=ro',uri=True)) as ledger:
            replies=[json.loads(raw) for raw, in ledger.execute("select data from log where label like 'admission:%' order by seq")]
        verbs=[r['state'] for r in replies]
        if policy=='bounded' and not hard:
            c.require(verbs[0]=='block' and verbs[-1]=='release' and verbs.count('hold')>=2 and
                      replies[-1]['request']['expires']-replies[1]['request']['expires']>=6*10**9,'incorrect quiet period')
        else:c.require(not verbs,'hard guard incorrectly tolerated')
        print('authenticated receipts',verbs,flush=True)
        if long_run:
            with closing(sqlite3.connect((p.folder/'paper.sqlite3').as_uri()+'?mode=ro',uri=True)) as db:
                batches=[json.loads(zlib.decompress(raw)) for raw, in db.execute('select payload from decisions where t>=? order by t',(current['slot'],))]
            c.require(len(batches)>=3 and any(not a['risk_allowed'] for a in batches) and
                      all(0<=a['finished_ms']-a['timestamp_ms']<100 and set(a['predictions'])=={'VOL','NET','FIX','GATE','REG'} for a in batches),
                      'simultaneous deadline or veto coverage')
            print('real-time decision latency and admission',[(a['finished_ms']-a['timestamp_ms'],a['risk_allowed']) for a in batches],flush=True)
        c.require(end['session'][-1]==1 and end['slot']==end['session'][-2], 'unclean resource drain')
        c.require(end['cohort']==before['cohort'] and end['plans']==before['plans'], 'changed cohort')
        for role,acct in end['accounts'].items():
            c.require(acct['cash']==before['accounts'][role]['cash'] and not acct['position'] and
                      acct['turnover']==before['accounts'][role]['turnover'],'unexpected accounting change')
        with closing(sqlite3.connect((p.folder/'paper.sqlite3').as_uri()+'?mode=ro',uri=True)) as db:
            c.require(db.execute('pragma integrity_check').fetchall()==[('ok',)],'invalid journal')
            internal=db.execute('select count(*) from (select t,lag(t) over(order by t) prev from ticks where t between ? and ?) where t-prev<>100',(initial,end['slot'])).fetchone()[0]
            print(json.dumps(dict(policy=policy,internal_grid_gaps=internal,advance_ms=end['slot']-initial,
                                  session=end['session'],decision_delta=end['decisions']-before['decisions'])),flush=True)
        # Reopen the same enrolled fixture under the original policy, with vacant locks.
        rollback=launch(p,'original')
        try:
            wait(lambda:state(p)['slot']>end['slot'] and state(p)['session'][0]!=end['session'][0],90)
            resumed=state(p)
            c.require(resumed['session'][1]==end['slot'] and resumed['cohort']==end['cohort'] and
                      resumed['plans']==end['plans'],'rollback checkpoint changed')
        finally:ctl('stop',rollback)
        c.require(state(p)['session'][-1]==1,'rollback worker did not drain normally')
        print('rollback and journal recovery passed',flush=True)
    finally:
        ctl('stop',name)


def switch_test():
    sys.path.insert(0,str(HERE))
    from release_pair import prepare as prepare_pair,select_release
    base=BASE/'rehearsals'/('gate-five-test-'+uuid.uuid4().hex)
    base.mkdir(mode=0o700)
    p=fixture.layout(base)
    prepare(p)
    active,alternate=base/'release-live',base/'release-reserve'
    shutil.copytree(BASE/'host',active)
    previous,new=prepare_pair(active,STAGE,alternate)
    def switch(desired,other):
        with ExitStack() as locks:
            for path in (base/'control/controller.lock',base/'control/child.lock',p.folder.parent/'single_writer.lock',
                         p.folder/'writer.lock',p.legacy/'paper_state/writer.lock'):
                locks.enter_context(c.locked(path,True))
            select_release(active,alternate,desired,other)
    switch(new,previous)
    before=state(p)
    name=launch(p,'selected')
    print(base,name,flush=True)
    try:
        wait(lambda:state(p)['slot']>before['slot']+1000,90)
        time.sleep(4)
        (base/'pages.json').write_text('[100,11]')
        wait(lambda:show(name)['SubState']=='failed',35)
        stopped=state(p)
        failed=show(name)
        c.require(failed['MainPID']=='0' and stopped['session'][-1]==1,'worker not cleanly drained')
        switch(previous,new)
        # Re-enter the operation after an interruption between exchange and start.
        switch(previous,new)
        ctl('--job-mode=fail','start',name)
        wait(lambda:state(p)['slot']>stopped['slot'],90)
        restored=state(p)
        running=show(name)
        c.require(running['SubState']=='running' and running['InvocationID']!=failed['InvocationID'] and
                  restored['session'][1]==stopped['slot'] and restored['cohort']==before['cohort'] and
                  restored['plans']==before['plans'], 'normal same-unit recovery failed')
        c.create(base/'switch-verified.json',c.canonical(dict(unit=name,before=failed['InvocationID'],
                 after=running['InvocationID'],checkpoint=stopped['slot'],previous=previous,candidate=new)))
    finally:ctl('stop',name)
    c.require(state(p)['session'][-1]==1,'final graceful close failed')
    print('same-unit release exchange, interrupted rollback and bounded normal start passed',flush=True)


if __name__=='__main__':
    if sys.argv[1]=='switch':switch_test()
    elif sys.argv[1]=='run':
        exercise(sys.argv[2], '--warm' in sys.argv or '--prefix' in sys.argv, '--prefix' in sys.argv,'--timings' in sys.argv,'--hard' in sys.argv)
    else:
        service(fixture.layout(Path(sys.argv[1])),sys.argv[2],sys.argv[3])
