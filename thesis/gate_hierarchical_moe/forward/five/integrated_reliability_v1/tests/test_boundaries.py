import importlib.util,itertools,os,sqlite3,sys,tempfile,time,unittest
from contextlib import closing,contextmanager
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'candidate-host')]
import live_health,stopped_boundary,shadow_swap
class Boundaries(unittest.TestCase):
    def test_only_rollback_accepts_empty_recent_slot(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'journal.sqlite3'
            with closing(sqlite3.connect(p)) as db:
                db.execute('create table ticks(t integer primary key,exchange_ms,receive_ms)')
                t=time.time_ns()//1000000;db.execute('insert into ticks values(?,?,?)',(t,None,None));db.commit()
            opener=lambda path:sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
            with live_health.fresh_transaction(opener,p,True) as cx:self.assertTrue(cx.in_transaction)
            with patch.object(live_health.time,'monotonic',side_effect=[0,26]),self.assertRaises(RuntimeError):
                with live_health.fresh_transaction(opener,p):pass
            with closing(sqlite3.connect(p)) as db:
                db.execute('update ticks set exchange_ms=?,receive_ms=?',(t+1000,t+500));db.commit()
            with self.assertRaises(RuntimeError):
                with live_health.fresh_transaction(opener,p,True):pass
    def test_stopped_predecessor_cannot_match_another_failure(self):
        inv='a'*32;unit='fixture';uid=os.getuid()
        started=dict(_COMM='systemd',USER_UNIT=unit,USER_INVOCATION_ID=inv,_BOOT_ID='boot',__MONOTONIC_TIMESTAMP='100',MESSAGE='Started '+unit)
        err=dict(_SYSTEMD_USER_UNIT=unit,_SYSTEMD_INVOCATION_ID=inv,_BOOT_ID='boot',_UID=str(uid),_PID='12',__MONOTONIC_TIMESTAMP='200',MESSAGE='RuntimeError: guard channel failed after clean accounting drain')
        parent=dict(err,_PID='33',__MONOTONIC_TIMESTAMP='201',MESSAGE='RuntimeError: successor exited with a failure')
        stop=dict(started,__MONOTONIC_TIMESTAMP='202',MESSAGE=unit+': Start request repeated too quickly.')
        fn=lambda l:stopped_boundary.evidence(l,inv,unit,12,uid)
        self.assertTrue(fn([started,err,parent,stop]))
        for change in (dict(_PID='13'),dict(_UID='wrong'),dict(_BOOT_ID='other'),dict(MESSAGE='RuntimeError: other')):
            self.assertFalse(fn([started,dict(err,**change),parent,stop]))
        self.assertFalse(fn([started,err,parent]))
        self.assertFalse(fn([started,err,parent,stop,dict(started,__MONOTONIC_TIMESTAMP='205',USER_INVOCATION_ID='b'*32)]))
    def test_exact_parent_thresholds_and_quiet_period_match(self):
        path=ROOT.parent/'host/shadow_swap.py'
        spec=importlib.util.spec_from_file_location('reference_guard',path)
        ref=importlib.util.module_from_spec(spec);sys.modules[spec.name]=ref;spec.loader.exec_module(ref)
        def obs(t,delta=(0,0),memory=6*1024**2,psi=(0,0),io=(0,0),warning=(),alert=None):
            return shadow_swap.Observation(t,*delta,memory,psi,io,tuple(alert if alert is not None else (['swap_activity'] if any(delta) else [])),warning,True,True)
        values=itertools.product(((0,0),(4096,0),(32768,0),(36864,0),(0,4096),(-1,0)),
              (2097151,2097152,4194303,4194304),( (0,0),(4.9,.99),(5,0),(0,1)),((0,0),(19.9,4.9),(20,0),(0,5)))
        for delta,mem,psi,io in values:
            a=ref.ShadowGuard();b=shadow_swap.ShadowGuard()
            for item in (obs(1),obs(3,delta,mem,psi,io),obs(5),obs(7),obs(9),obs(11),obs(13,delta)):
                self.assertEqual(a.observe(item),b.observe(item))
            if b.drained:self.assertTrue(b.reason)
