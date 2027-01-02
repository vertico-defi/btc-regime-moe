"""Execute the full switch state machine against a real disposable SQLite file."""
from contextlib import ExitStack,closing,nullcontext
import json,sqlite3,tempfile,time,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from support import ROOT
import upgrade as u

class Controller(unittest.TestCase):
    def exercise(self,backup_fails=False,candidate_fails=False,initially_stopped=False):
        with tempfile.TemporaryDirectory() as td,ExitStack() as stack:
            base=Path(td)
            def override(obj,name,value):stack.enter_context(patch.object(obj,name,value))
            for n in ('E','D','REC','INST','LIVE','CAND'):
                root=base/n;root.mkdir();override(u,n,root)
            for root,tag in ((u.E,'new'),(u.D,'old')):
                for n in (u.HELP,u.UNIT,'recover.next.py','release.json'):(root/n).write_text(tag+n)
            for dst,n in ((u.INST,u.UNIT),(u.INST,u.HELP),(u.REC,u.HELP)):(dst/n).write_bytes((u.D/n).read_bytes())
            (u.REC/'recover.py').write_bytes((u.D/'recover.next.py').read_bytes())
            (u.E/u.AUX).write_bytes(b'isolated forecast unit');(u.E/u.HOOK).write_bytes(b'hook');(u.REC/'chain.py').write_bytes(b'chain')
            for path,tag in ((u.LIVE,'prior'),(u.CAND,'candidate')):(path/'owner.py').write_text(tag)
            initial=u.fingerprint(u.LIVE);new=u.fingerprint(u.CAND)
            db=base/'accounting.sqlite3'
            with closing(sqlite3.connect(db)) as cx:cx.execute('create table evidence(x)');cx.execute('insert into evidence values(1)');cx.commit()
            override(u.s,'DB',db)
            now=int(time.time())//60*60+10
            override(u.time,'time',lambda:now)
            state={'paper':'failed' if initially_stopped else 'active','inv':'old','capture':True}
            def fragment():return u.D if u.fingerprint(u.LIVE)==initial else u.E
            cut={'session':['sid',None,1,now*1000,None,1],'flat':True,'slot':now*1000,'accounts':{'fixture':{'cash':10000}},
                 'cohort':{'five':{}},'plan':'plan'}
            plan=dict(before=initial,after=new,chain=u.c.sha(u.REC/'chain.py'),aux_unit=u.c.sha(u.E/u.AUX),hook_unit=u.c.sha(u.E/u.HOOK),
                      switch_until=now+3600,rollback_until=now+14400,grant='grant',predecessor=u.c.sha(u.D/'release.json'),
                      enrollment=2,frozen='frozen',source_invocation='old',prior_stopped=initially_stopped,version='bounded-causal-l1-v3')
            def view(rollback=False):
                h=dict(invocation=state['inv'],parameter_manifest='frozen',frames=[dict(t0=2)],free_bytes=40*2**30,required_bytes=32*2**30)
                if state['paper']=='failed':h['stopped']=cut
                return SimpleNamespace(fingerprint='grant',amendment={'release_sha256':u.c.sha(fragment()/'release.json')}),h
            def command(*args):
                if args==('daemon-reload',):return
                if args[-1]==u.UNIT:state['capture']=True;return
                self.assertEqual(args[-1],u.c.UNIT)
                if 'stop' in args:state['paper']='inactive'
                else:state.update(paper='active',inv=fragment().name)
            override(u.c,'ctl',command)
            override(u.c,'show',lambda unit:dict(ActiveState='inactive' if unit in (u.HOOK,u.AUX) else state['paper'],InvocationID=state['inv']))
            override(u,'sealed',lambda:plan);override(u,'prior_production',view)
            override(u,'native_room',lambda *args:True);override(u,'prior_capture',lambda *args:None)
            override(u.s.ctl,'jobs',lambda c:None);override(u.s.ctl,'receiver',lambda c:None)
            override(u.s,'wait_stop',lambda:None);override(u.s,'leases',nullcontext)
            override(u.s,'stopped',lambda:state['paper']!='active')
            def snap():
                if state['paper']=='active':
                    return dict(cut,session=['sid',None,1,None,None,None])
                return cut
            override(u.first,'snapshot',snap)
            def prices(cx):
                self.assertEqual(cx.execute('select x from evidence').fetchall(),[(1,)])
                if backup_fails:raise RuntimeError('copy check failure')
                return cut
            override(u.s,'prices',prices)
            def stop():state['capture']=False;return 0
            override(u,'stop_capture',stop)
            def capture(source,after=0):
                self.assertTrue(state['capture'])
                if candidate_fails and source==u.E:raise RuntimeError('candidate capture failed')
                return (now*1000,1,'fixture')
            override(u,'capture_ready',capture)
            if backup_fails or candidate_fails:
                with self.assertRaises(RuntimeError):u.switch(True)
            else:
                u.switch(True);self.assertEqual(u.fingerprint(u.LIVE),new)
                self.assertEqual(state['paper'],'active');u.switch(False)
            self.assertEqual(u.fingerprint(u.LIVE),initial)
            self.assertTrue(state['capture'])
            self.assertEqual(state['paper']=='active',not initially_stopped)
            with closing(sqlite3.connect(db)) as cx:self.assertEqual(cx.execute('select x from evidence').fetchall(),[(1,)])
    def test_running_roundtrip(self):self.exercise()
    def test_stopped_predecessor_rollback_preserves_lifecycle(self):self.exercise(initially_stopped=True)
    def test_invalid_backup_resumes_verified_predecessor(self):self.exercise(backup_fails=True)
    def test_candidate_capture_failure_restores_predecessor(self):self.exercise(candidate_fails=True)
