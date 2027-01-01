"""Run the same final bounded dispatch against one disposable failed systemd unit."""
from pathlib import Path
import json,sys,tempfile,uuid,subprocess,time
from types import SimpleNamespace
d=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(d/'source'))
from unit_adapter import show,ctl,require,create
from chain import dispatch
def wait(unit,expected):
    end=time.monotonic()+15
    while time.monotonic()<end:
        s=show(unit)
        if s['ActiveState']==expected:return s
        time.sleep(.15)
    raise RuntimeError('fixture state '+str(s))
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);name='gate-five-recovery-test-'+uuid.uuid4().hex+'.service'
    definition=p/name
    definition.write_text('[Service]\nType=oneshot\nRemainAfterExit=yes\nNice=19\nSendSIGKILL=no\nExecStart=/usr/bin/test -f '+str(p/'ready')+'\n')
    ctl('link',str(definition));ctl('daemon-reload');ctl('--no-block','start',name)
    s=wait(name,'failed')
    def eligible(s):return s['Id']==name and s['ActiveState']=='failed' and s['MainPID']=='0'
    host=SimpleNamespace(UNIT=name,show=show,ctl=ctl,require=require,create=create,canonical=lambda x:json.dumps(x).encode())
    args=(p/'checkpoint',p/'invocation',s['InvocationID'],123,'fixture')
    try:
        try:dispatch(host,eligible,lambda:False,*args)
        except RuntimeError:pass
        else:raise AssertionError('unsafe rate limit')
        assert not args[0].exists()
        (p/'ready').touch()
        dispatch(host,eligible,lambda:True,*args);wait(name,'active')
        try:dispatch(host,eligible,lambda:True,*args)
        except RuntimeError:pass
        else:raise AssertionError('duplicate dispatch')
        assert json.loads(args[0].read_text())['checkpoint']==123
        print('Actual disposable reset/start, rate rejection, durable receipt and duplicate rejection passed.')
    finally:
        ctl('stop',name)
        link=Path.home()/'.config/systemd/user'/name
        if link.is_symlink() and link.resolve()==definition:link.unlink()
        ctl('daemon-reload')
