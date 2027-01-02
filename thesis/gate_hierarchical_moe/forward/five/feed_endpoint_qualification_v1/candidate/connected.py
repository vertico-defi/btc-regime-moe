"""An independent recorder service and a systemd-supervised, enrolled parent/worker fixture."""
import asyncio,json,os,signal,sqlite3,subprocess,sys,time,uuid
from contextlib import closing
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE/'tests')]
import rehearsal as r
from support import capture,Feed,health

async def recorder(base):
    stop=asyncio.Event()
    asyncio.get_running_loop().add_signal_handler(signal.SIGTERM,stop.set)
    class PublicFixture(Feed):
        async def recv(self):
            if (base/'silent').exists():
                await asyncio.sleep(.035)
                return '{"channel":"spot.order_book","event":"subscribe"}'
            return await super().recv()
    await capture.record(PublicFixture(),base/'synthetic-capture.sqlite3',stop,guard=lambda *_:True,meter=lambda *_:health())
def exercise():
    available=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
    assert available>=5*1024**2 and __import__('shutil').disk_usage(HERE).free>33854097518+768*1024**2
    base=r.BASE/'rehearsals'/('gate-five-test-'+uuid.uuid4().hex)
    base.mkdir(mode=0o700)
    p=r.fixture.layout(base);r.prepare(p);before=r.state(p)
    capname=base.name+'-capture.service'
    subprocess.run(['systemd-run','--user','--quiet','--unit='+capname,'--property=Type=exec',
        '--property=Restart=no','--property=SendSIGKILL=no','--property=TimeoutStopSec=infinity',
        '--property=Nice=19','--property=IOSchedulingClass=idle','--property=MemoryMax=128M',
        '--setenv=OPENBLAS_NUM_THREADS=1',str(r.c.PY),'-I','-B',__file__,'capture',str(base)],check=True)
    name=None
    def latest():
        with closing(sqlite3.connect((base/'synthetic-capture.sqlite3').as_uri()+'?mode=ro',uri=True)) as db:
            return db.execute('select t,quote from frame order by t desc limit 1').fetchone()
    def receipts():
        with closing(sqlite3.connect((base/'control/transition.sqlite3').as_uri()+'?mode=ro',uri=True)) as db:
            return [json.loads(v) for v, in db.execute("select data from log where label like 'admission:%' order by seq")]
    def pulse(v):
        tmp=base/'pages.next';tmp.write_text(json.dumps(v));tmp.replace(base/'pages.json')
    try:
        r.wait(lambda:(base/'synthetic-capture.sqlite3').exists(),10)
        name=r.launch(p,'bounded')
        r.wait(lambda:r.state(p)['session'][0]!=before['session'][0] and r.state(p)['slot']>before['slot'],60)
        time.sleep(8)
        (base/'silent').touch()
        r.wait(lambda:latest()[1] is None,6)
        pulse([101,10])
        r.wait(lambda:any(x['state']=='block' and x['exchange'] is None for x in receipts()),8)
        r.wait(lambda:any(x['request']['verb']=='release' and x['state']=='hold' and x['exchange'] is None for x in receipts()),18)
        (base/'silent').unlink()
        r.wait(lambda:any(x['state']=='release' and x['exchange'] is not None for x in receipts()),10)
        pulse([101,11])
        r.wait(lambda:r.show(name)['SubState']=='failed',35)
        after=r.state(p);assert after['session'][-1]==1 and after['slot']==after['session'][-2]
        assert after['cohort']==before['cohort'] and after['plans']==before['plans']
        for k,a in after['accounts'].items():
            assert a['cash']==before['accounts'][k]['cash'] and not a['position'] and not a['pending_side']
        x=latest()[0];time.sleep(1);assert latest()[0]>x
        with closing(sqlite3.connect((p.folder/'paper.sqlite3').as_uri()+'?mode=ro',uri=True)) as db:
            assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
        print(json.dumps(dict(fixture=base.name,passed=True,verbs=[(v['request']['verb'],v['state']) for v in receipts()],
               clean_hard_stop=True,independent_capture_after_drain=True)),flush=True)
    finally:
        if name:r.ctl('stop',name)
        r.ctl('stop',capname)
if __name__=='__main__':
    os.umask(0o077)
    if len(sys.argv)>1:
        directory=Path(sys.argv[2]).resolve()
        assert directory.parent==r.BASE/'rehearsals' and directory.name.startswith('gate-five-test-')
        asyncio.run(recorder(directory))
    else:exercise()
