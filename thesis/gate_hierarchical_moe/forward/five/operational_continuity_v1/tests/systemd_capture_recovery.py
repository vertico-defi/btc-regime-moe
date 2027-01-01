"""Reproduce the installed user manager's rate limit on an isolated public-recorder fixture."""
import json,os,subprocess,sys,tempfile,time,uuid
from pathlib import Path
d=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(d/'source'))
import recover_capture as r

def ctl(*args):
    return subprocess.run(['systemctl','--user',*args],check=True,text=True,capture_output=True,timeout=10).stdout

def state(unit,want,seconds=12):
    until=time.monotonic()+seconds
    while time.monotonic()<until:
        s=r.show(unit)
        if s['ActiveState']==want:return s
        time.sleep(.15)
    raise RuntimeError('fixture did not reach '+want)

with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)
    name='gate-capture-test-'+uuid.uuid4().hex+'.service'
    code=p/'fixture.py'
    code.write_text("import time\nfrom pathlib import Path\nif not Path('ready').exists():\n time.sleep(.12)\n raise RuntimeError('capture headroom')\ntime.sleep(12)\n")
    unit=p/name
    unit.write_text('[Unit]\nStartLimitIntervalSec=3\nStartLimitBurst=2\n[Service]\nType=exec\nExecStart=/usr/bin/python3 '+str(code)+'\nWorkingDirectory='+str(p)+'\nRestart=on-failure\nRestartSec=200ms\nNice=19\nKillSignal=SIGTERM\nSendSIGKILL=no\n')
    ctl('link',str(unit));ctl('daemon-reload')
    try:
        ctl('--no-block','start',name)
        failure=state(name,'failed')
        def evidence():
            out=subprocess.check_output(['journalctl','--user','-b','-u',name,'-o','json','--no-pager'],text=True)
            return list(map(json.loads,out.splitlines()))
        rows=evidence()
        inv=failure['InvocationID']
        assert r.denial_for_health_exit(rows,inv,time.monotonic_ns()//1000,name,3_000_000) is None
        time.sleep(3.2)
        assert r.denial_for_health_exit(evidence(),inv,time.monotonic_ns()//1000,name,3_000_000) is not None
        (p/'ready').touch()
        ctl('--job-mode=fail','start',name)
        assert state(name,'active')['InvocationID']!=inv
        print('Actual unit, clean health-failure grouping, native rate limit, cooldown, ordinary single start: passed.')
    finally:
        ctl('stop',name)
        link=Path.home()/'.config/systemd/user'/name
        if link.is_symlink() and link.resolve()==unit:link.unlink()
        ctl('daemon-reload')
