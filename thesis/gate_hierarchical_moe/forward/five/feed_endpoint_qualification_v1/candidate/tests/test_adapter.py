"""Authenticated whole-helper dispatch against private units and a disposable SQLite prefix."""
from contextlib import ExitStack,closing
from pathlib import Path
import json,os,sqlite3,subprocess,tempfile,time,unittest
from unittest.mock import patch
from support import capture,health
import importlib.util
from support import ROOT
spec=importlib.util.spec_from_file_location('fixture_endpoint_capture_recovery',ROOT/'recover_capture.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
class Connected(unittest.TestCase):
    def test_signed_binding_dispatch_and_denials(self):
        real_check=subprocess.check_output
        with tempfile.TemporaryDirectory() as td,ExitStack() as stack:
            root=Path(td)/'source';units=Path(td)/'units';state=Path(td)/'state'
            for d in (root,units,state,state/'capture-recovery'):d.mkdir(mode=0o700)
            for n in ('recover_capture.py',*('capture.py','bounded_tape.py',r.UNIT,r.HOOK,r.TRIGGER,'release.json')):
                (root/n).write_text('fixture '+n)
            (root/'capture-sources.json').write_text(json.dumps({str(root/'capture.py'):r.sha(root/'capture.py')}))
            for n in (r.UNIT,r.HOOK,r.TRIGGER,r.TIMER):(units/n).write_text('fixture unit '+n)
            files={str(p):r.sha(p) for p in list(units.iterdir())+[x for x in root.iterdir() if x.name!='release.json']}
            doc=dict(files=files,release=r.sha(root/'release.json'),scope='known recorder transient only',
                     uid=os.getuid(),issued=time.time()-5,until=time.time()+300)
            cred=root/'capture-recovery.cred'
            cred.write_bytes(real_check(['systemd-creds','--user','--with-key=host','--name=gate-five-endpoint-capture-recovery',
                             'encrypt','-','-'],input=json.dumps(doc).encode()));cred.chmod(0o600)
            lock=state/'capture.lock';lock.touch(mode=0o600)
            db=state/'capture.sqlite3'
            with closing(sqlite3.connect(db)) as cx:
                cx.execute('create table frame(t,capture_ns)');cx.execute('insert into frame values(100,100000000)');cx.commit()
            db.chmod(0o600)
            inv='a'*32;mono=int(time.monotonic()*1e6)-301000000
            def show(n):
                return dict(Id=n,NeedDaemonReload='no',DropInPaths='',FragmentPath=str(units/n),
                   ActiveState='failed',SubState='failed',Job='',MainPID='0',Restart='no',UnitFileState='enabled',
                   Result='exit-code',ExecMainCode='1',ExecMainStatus='75',ExecMainPID='505',InvocationID=inv,
                   ExecMainExitTimestampMonotonic=str(mono))
            row=dict(_SYSTEMD_USER_UNIT=r.UNIT,_SYSTEMD_INVOCATION_ID=inv,_PID='505',_UID=str(os.getuid()),
                     _BOOT_ID=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-',''),
                     __MONOTONIC_TIMESTAMP=str(mono-1000),MESSAGE='CAPTURE_TRANSIENT capture guard sink_health')
            def output(argv,**opts):
                if argv[0]=='journalctl':return json.dumps(row)
                return real_check(argv,**opts)
            calls=[]
            # Restrict the fixture's only dispatch path to a local list. Credentials use the native host API.
            real_run=subprocess.run
            def run(args,*rest,**kwargs):
                if args[0]=='systemctl':
                    self.assertEqual(args,['systemctl','--user','--job-mode=fail','start',r.UNIT]);calls.append(args);return
                return real_run(args,*rest,**kwargs)
            for obj,name,value in ((r,'ROOT',root),(r,'UNITS',units),(r,'STATE',state),(capture,'DB',db),
                                   (r,'show',show),(capture,'health',lambda *_:health()),
                                   (subprocess,'check_output',output),(subprocess,'run',run)):
                stack.enter_context(patch.object(obj,name,value))
            saved=os.umask(0o077)
            try:
                self.assertEqual(r.recover()[0],'start_dispatched');self.assertEqual(r.recover()[0],'duplicate_incident')
                self.assertEqual(len(calls),1)
                row['MESSAGE']='CAPTURE_TRANSIENT unknown failure'
                with self.assertRaisesRegex(RuntimeError,'unmatched'):r.recover()
                (units/r.HOOK).write_text('changed')
                with self.assertRaisesRegex(RuntimeError,'changed recovery binding'):r.recover()
            finally:os.umask(saved)
