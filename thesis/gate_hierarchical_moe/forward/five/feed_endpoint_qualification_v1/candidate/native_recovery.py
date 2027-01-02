"""One real fixture denial, receiver-corroborated accounting restart and preserved journal."""
from contextlib import closing,contextmanager
import fcntl,importlib.util,io,json,os,socket,sqlite3,struct,subprocess,sys,tempfile,threading,time,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import connected
r=connected.r
import recover_capture as rate
import receiver,chain

def run(repeated=False):
    assert int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))>=5*1024**2
    assert __import__('shutil').disk_usage(HERE).free>33854097518+768*1024**2
    base=r.BASE/'rehearsals'/('gate-five-test-'+uuid.uuid4().hex)
    base.mkdir(mode=0o700);p=r.fixture.layout(base);r.prepare(p)
    before=r.state(p)
    def cap():
        with closing(sqlite3.connect((base/'synthetic-capture.sqlite3').as_uri()+'?mode=ro',uri=True)) as db:
            return db.execute('select t,stream,quote from frame order by t desc limit 1').fetchone()
    with tempfile.TemporaryDirectory() as td,socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as sock:
        dest=Path(td)/'sink';sock.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1);sock.bind(str(dest));sock.settimeout(.2)
        (base/'receiver-path').write_text(str(dest))
        records=[];stop=threading.Event()
        boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
        def receive():
            while not stop.is_set():
                try:raw,anc,flags,_=sock.recvmsg(receiver.CAP,socket.CMSG_SPACE(12))
                except socket.timeout:continue
                for level,kind,data in anc:
                    if level==socket.SOL_SOCKET and kind==socket.SCM_CREDENTIALS:
                        d=receiver.accept(raw,struct.unpack("3i",data)[1],flags,time.monotonic_ns(),boot)
                        if d is not None:records.append(d)
        collector=threading.Thread(target=receive,daemon=True);collector.start()
        capname=base.name+'-capture.service'
        subprocess.run(['systemd-run','--user','--quiet','--unit='+capname,'--property=Type=exec',
            '--property=Restart=no','--property=Nice=19','--property=IOSchedulingClass=idle','--property=MemoryMax=128M',
            '--property=SendSIGKILL=no','--property=TimeoutStopSec=infinity','--setenv=OPENBLAS_NUM_THREADS=1',
            str(r.c.PY),'-I','-B',str(HERE/'connected.py'),'capture',str(base)],check=True)
        name=None
        try:
            r.wait(lambda:(base/'synthetic-capture.sqlite3').exists(),10)
            name=r.launch(p,'bounded',limited=True);print('Disposable accounting unit',name,flush=True)
            r.wait(lambda:r.state(p)['session'][0]!=before['session'][0] and r.state(p)['slot']>before['slot'],60)
            time.sleep(8);cap_start=cap()
            tmp=base/'pages.next'
            if repeated:
                tmp.write_text('[101,10]');tmp.replace(base/'pages.json')
                time.sleep(.35)
                tmp.write_text('[102,10]')
            else:
                tmp.write_text('[100,11]')
            tmp.replace(base/'pages.json')
            r.wait(lambda:r.show(name)['ActiveState']=='failed',40)
            state=r.show(name);inv=state['InvocationID']
            spec=importlib.util.spec_from_file_location('fixture_new_account_recovery',HERE/'recover.next.py')
            helper=importlib.util.module_from_spec(spec);sys.modules[spec.name]=helper;spec.loader.exec_module(helper)
            chain.UNIT=name;helper.c.UNIT=name
            def incident():
                rows=list(map(json.loads,subprocess.check_output(['journalctl','--user','-b','-u',name,'--no-pager','-o','json'],text=True).splitlines()))
                return (helper.repeat_failure if repeated else chain.classify)(rows,inv,time.monotonic_ns()//1000)
            event=r.wait(incident,10);cut=r.state(p)
            checkpoint=helper.corroborate(event,[x for x in records if x['invocation']==inv],cut['session'][0])
            assert cut['session'][-1]==1 and cut['slot']==checkpoint and cut['cohort']==before['cohort'] and cap()[1]==cap_start[1]
            if repeated:
                assert any(x['invocation']==inv and x['sequence']==999 and x.get('first_failure')==event['repeat'] for x in records)
                assert checkpoint>=event['repeat']['slot'] and all(not a['pending_side'] and not a['position'] for a in cut['accounts'].values())
                print(json.dumps(dict(passed=True,predicate=event['repeat']['predicate'],stage=event['repeat']['stage'],fixture=base.name,independent_receiver=True)),flush=True)
                return
            def same():
                st=r.show(name);assert st['ActiveState']=='failed' and st['InvocationID']==inv and st['MainPID']=='0'
            def age():return time.monotonic()-event['denial']/1e6
            @contextmanager
            def preflight():
                # This service is disposable. The worker itself authenticates its fixture grant on every start.
                same();assert r.state(p)==cut
                with closing(sqlite3.connect((p.folder/'paper.sqlite3').as_uri()+'?mode=ro',uri=True)) as db:
                    assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
                for path in (p.folder/'writer.lock',p.folder.parent/'single_writer.lock',p.legacy/'paper_state/writer.lock'):
                    with path.open('rb') as f:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
                for _ in range(25):
                    same();t,stream,blob=cap()
                    assert stream==cap_start[1] and blob and 0<=time.time()*1000-json.loads(blob)['exchange_ms']<=2000
                    if _<24:time.sleep(5)
                yield
            with closing(sqlite3.connect(base/'fixture-attempts.sqlite3',isolation_level=None)) as db:
                rate.ledger(db)
                def dispatch():return rate.dispatch(db,inv,age,[],preflight,same,lambda:r.ctl('--job-mode=fail','start',name))
                reason,delay=dispatch();assert reason=='progressive_backoff'
                print('Confirmed genuine fixture denial and receiver evidence. Waiting the real five-minute backoff.',flush=True)
                time.sleep(delay+.2)
                assert dispatch()[0]=='start_dispatched'
                assert dispatch()[0]=='duplicate_incident'
            r.wait(lambda:r.state(p)['slot']>checkpoint and r.state(p)['session'][0]!=cut['session'][0],60)
            renewed=r.state(p)
            assert renewed['session'][1]==checkpoint and renewed['cohort']==before['cohort'] and renewed['plans']==before['plans']
            assert all(a['cash']==cut['accounts'][k]['cash'] and not a['pending_side'] and not a['position'] for k,a in renewed['accounts'].items())
            assert cap()[1]==cap_start[1]
            print(json.dumps(dict(passed=True,fixture=base.name,actual_backoff=True,quiet_recheck_seconds=120,
                  preserved_accounting=True,same_recorder=True,duplicate_refused=True)),flush=True)
        finally:
            if name:r.ctl('stop',name)
            r.ctl('stop',capname);stop.set();collector.join(timeout=1)
if __name__=='__main__':os.umask(0o077);run(sys.argv[1:]==['repeat'])
