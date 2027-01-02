"""One disposable systemd unit, real five-minute backoff and six-second resource check."""
from contextlib import closing
from pathlib import Path
import asyncio,fcntl,json,os,signal,sqlite3,subprocess,sys,tempfile,time,uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
from support import Feed,health,capture,ROOT
import recover_capture as r
def ctl(*args):
    return subprocess.check_output(['systemctl','--user',*args],text=True,timeout=12)

async def worker(folder,verify):
    stop=asyncio.Event()
    asyncio.get_running_loop().add_signal_handler(signal.SIGTERM,stop.set)
    begin=time.monotonic()
    def meter(*_):
        if not (folder/'restore').exists() and time.monotonic()-begin>1.3:
            return health(io=(20,0))
        return health()
    path=folder/'capture.sqlite3'
    await capture.record(Feed(),path,stop,guard=lambda *_:True,meter=meter,verify_identity=verify)

def run(folder):
    name='gate-capture-fixture-'+uuid.uuid4().hex+'.service'
    (folder/'capture.lock').touch(mode=0o600)
    sink=capture.Sink(folder/'capture.sqlite3')
    stamp=(capture.now_ms()//100-5)*100
    sink.frames.put_nowait((stamp,stamp*10**6,'fixture-prefix',0,None,0,0))
    sink.closing.set();sink.start();sink.join()
    assert sink.error is None
    subprocess.run(['systemd-run','--user','--quiet','--unit='+name,'--property=Type=exec',
        '--property=Restart=no','--property=Nice=19','--property=MemoryMax=96M','--property=SendSIGKILL=no',
        '--property=TimeoutStopSec=infinity',sys.executable,'-I','-B',__file__,'worker',str(folder)],check=True)
    try:
        until=time.monotonic()+15
        while (st:=r.show(name))['ActiveState']!='failed':
            assert time.monotonic()<until
            time.sleep(.2)
        inv=st['InvocationID']
        boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
        logs=subprocess.check_output(['journalctl','--user','-b','_SYSTEMD_INVOCATION_ID='+inv,'-o','json','--no-pager'],text=True)
        end=r.incident(st,map(json.loads,logs.splitlines()),boot,time.monotonic_ns()//1000,name,'transient')
        age=lambda:time.monotonic()-end/1e6
        r.STATE=folder;capture.DB=folder/'capture.sqlite3'
        capture.health=lambda *_:health()
        def same():assert r.show(name)['InvocationID']==inv and r.show(name)['ActiveState']=='failed'
        def start():ctl('--job-mode=fail','start',name)
        with closing(sqlite3.connect(folder/'attempts.sqlite3',isolation_level=None)) as db:
            r.ledger(db)
            result=r.dispatch(db,inv,age,[],r.preflight,same,start)
            assert result[0]=='progressive_backoff'
            print('Observed native exit 75, matching journal identity, initial backoff; waiting 300 s.',flush=True)
            with closing(sqlite3.connect(capture.DB)) as cx:
                prefix=cx.execute('select * from frame order by t').fetchall()
            assert len(prefix)>4
            (folder/'restore').touch()
            time.sleep(result[1]+.1)
            assert r.dispatch(db,inv,age,[],r.preflight,same,start)[0]=='start_dispatched'
            assert r.dispatch(db,inv,age,[],r.preflight,same,start)[0]=='duplicate_incident'
            time.sleep(2)
            fresh=r.show(name)
            assert fresh['ActiveState']=='active' and fresh['InvocationID']!=inv
            with closing(sqlite3.connect(capture.DB)) as cx:
                rows=cx.execute('select * from frame order by t').fetchall()
                assert cx.execute('pragma integrity_check').fetchall()==[('ok',)]
                assert prefix==rows[:len(prefix)] and len({row[2] for row in rows})==3 and rows[-1][4]
        print('PASS native one-time dispatch, new invocation, preserved SQLite prefix and fresh synthetic books',flush=True)
    finally:
        ctl('stop',name)

if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)>1:
        folder=Path(sys.argv[2]);sys.exit(capture.run_verified(lambda verify:asyncio.run(worker(folder,verify)),folder,folder/'capture.sqlite3'))
    else:
        with tempfile.TemporaryDirectory() as td:run(Path(td))
