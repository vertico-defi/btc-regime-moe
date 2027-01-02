"""Use the real file installers and atomic directory exchange in a disposable tree."""
import hashlib,json,os,sqlite3,sys,tempfile,unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
from support import ROOT
class Switch(unittest.TestCase):
    def test_scoped_forward_and_reverse(self):
        import upgrade as u
        with tempfile.TemporaryDirectory() as td,ExitStack() as overrides:
            base=Path(td)
            names=('E','D','REC','INST','LIVE','CAND')
            for n in names:
                d=base/n;d.mkdir(mode=0o700);overrides.enter_context(patch.object(u,n,d))
            for root,tag in ((u.E,'new'),(u.D,'old')):
                for n in (u.HELP,u.UNIT,'recover.next.py'):
                    (root/n).write_text(tag+' '+n)
            for dst,n in ((u.INST,u.UNIT),(u.INST,u.HELP),(u.REC,u.HELP)):
                (dst/n).write_bytes((u.D/n).read_bytes())
            (u.REC/'recover.py').write_bytes((u.D/'recover.next.py').read_bytes())
            (u.E/u.AUX).write_bytes(b'isolated forecast unit');(u.E/u.HOOK).write_bytes(b'isolated hook')
            (u.REC/'chain.py').write_text('unchanged')
            for path,tag in ((u.LIVE,'prior'),(u.CAND,'candidate')):(path/'owner.py').write_text(tag)
            plan=dict(before=u.fingerprint(u.LIVE),after=u.fingerprint(u.CAND),chain=u.c.sha(u.REC/'chain.py'),
                      aux_unit=u.c.sha(u.E/u.AUX),hook_unit=u.c.sha(u.E/u.HOOK))
            original=plan['before'];calls=[]
            def ctl(*args):
                self.assertEqual(args,('daemon-reload',));calls.append(args)
            overrides.enter_context(patch.object(u.c,'ctl',ctl))
            overrides.enter_context(patch.object(u.c,'show',lambda n:{'ActiveState':'inactive'}))
            u.config(plan,True)
            self.assertEqual(u.fingerprint(u.LIVE),plan['after'])
            self.assertEqual((u.INST/u.HOOK).read_bytes(),(u.E/u.HOOK).read_bytes())
            u.config(plan,False)
            self.assertFalse((u.INST/u.AUX).exists());self.assertEqual(original,u.fingerprint(u.LIVE));self.assertFalse((u.INST/u.HOOK).exists())
            for root,n in ((u.REC,u.HELP),(u.INST,u.UNIT),(u.INST,u.HELP)):
                self.assertEqual((root/n).read_bytes(),(u.D/n).read_bytes())
            self.assertEqual((u.REC/'recover.py').read_bytes(),(u.D/'recover.next.py').read_bytes())
            self.assertEqual(len(calls),2)
    def test_scientific_and_release_scope(self):
        old=ROOT.parent/'host';new=ROOT/'candidate-host'
        allowed={'cutover.py','continuity.py','veto.py','guarded_loop.py','shadow_swap.py','successor.py','telemetry.py'}
        diff={p.relative_to(old).as_posix() for p in old.rglob('*') if p.is_file()
              and (new/p.relative_to(old)).read_bytes()!=p.read_bytes()}
        self.assertEqual(diff,allowed)
        self.assertEqual((new/'continuity.py').read_text().replace('operations_20270102_endpoint','operations_20270101_v3'),
                         (old/'continuity.py').read_text())
        previous=ROOT.parent/'operations_20270102_capture'
        for name in ('capture.py','bounded_tape.py','recover_capture.py'):
            self.assertEqual((ROOT/name).read_text().replace('gate-five-endpoint-capture-recovery','gate-five-capture-recovery-v4'),
                             (previous/name).read_text())
    def test_decisions_must_follow_switch_and_match_five_before_deadline(self):
        import transition,zlib
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'paper.sqlite3'
            with sqlite3.connect(path) as db:
                db.execute('create table decisions(t,payload)')
                def insert(t,delay=3):
                    a=dict(timestamp_ms=t,on_time=True,finished_ms=t+delay,predictions=dict.fromkeys(('VOL','NET','FIX','GATE','REG')),
                           continuity_policy='exact-endpoints-l1-v1')
                    db.execute('insert into decisions values(?,?)',(t,zlib.compress(json.dumps(a).encode())));db.commit()
                for t in (60000,120000,180000):insert(t)
                self.assertTrue(transition.batch_ready(path,59000,182000))
                self.assertFalse(transition.batch_ready(path,120000,182000))
                self.assertFalse(transition.batch_ready(path,59000,270000))
                insert(240000,100)
                self.assertFalse(transition.batch_ready(path,59000,241000))
