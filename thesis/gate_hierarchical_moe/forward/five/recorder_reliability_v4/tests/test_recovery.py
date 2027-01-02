from contextlib import closing,nullcontext,contextmanager
import json,os,sqlite3,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from support import capture,health
import recover_capture as r
class Recovery(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:',isolation_level=None)
        r.ledger(self.db)
        self.now=200000.;self.inv='a'*32;self.calls=0
    def tearDown(self):self.db.close()
    def start(self):self.calls+=1
    def dispatch(self,age=10000,prior=(),same=lambda:None,start=None,preflight=nullcontext):
        return r.dispatch(self.db,self.inv,lambda:age,prior,preflight,same,start or self.start,lambda:self.now)
    def test_duplicates_and_rolling_cap_are_distinct(self):
        self.assertEqual(self.dispatch(prior=[self.now-12,self.now-100]),('hourly_budget',3500))
        self.assertEqual(self.dispatch(),('start_dispatched',0))
        self.assertEqual(self.dispatch(prior=[self.now-12,self.now-100]),('duplicate_incident',0))
        self.assertEqual(self.calls,1)
    def test_recoverable_after_quota_and_progressive_delays(self):
        for count,wait in enumerate([300,600,1200,2400,3600,3600]):
            recent=[self.now-5000-n*1000 for n in range(count)]
            self.assertEqual(self.dispatch(age=0,prior=recent),('progressive_backoff',wait))
        self.assertEqual(self.dispatch(age=300,prior=[self.now-72000]*4),('start_dispatched',0))
    def test_preflight_and_identity_races(self):
        @contextmanager
        def conflict():raise BlockingIOError();yield
        with self.assertRaises(BlockingIOError):self.dispatch(preflight=conflict)
        def changed():raise RuntimeError('changed')
        with self.assertRaisesRegex(RuntimeError,'changed'):self.dispatch(same=changed)
        self.assertEqual(self.db.execute('select count(*) from attempt').fetchone()[0],0)
        checks=iter([False,True])
        def late():
            if next(checks):changed()
        with self.assertRaisesRegex(RuntimeError,'changed'):self.dispatch(same=late)
        self.assertEqual(self.calls,0)
        self.assertEqual(self.dispatch()[0],'progressive_backoff')
    def test_reserved_failure_not_permanently_poisoned(self):
        def refused():raise RuntimeError('native start refused')
        with self.assertRaisesRegex(RuntimeError,'native'):self.dispatch(start=refused)
        self.assertEqual(self.dispatch(),('progressive_backoff',600))
        self.now+=600
        self.assertEqual(self.dispatch(),('start_dispatched',0))
        self.assertEqual(self.calls,1)
    def test_future_receipts_fail_closed(self):
        with self.assertRaisesRegex(RuntimeError,'clock'):self.dispatch(prior=[self.now+1])
    def test_identity_chronology_and_unknown_alerts(self):
        row=dict(_SYSTEMD_USER_UNIT=r.UNIT,_SYSTEMD_INVOCATION_ID=self.inv,_UID=str(os.getuid()),_PID='565',
                 _BOOT_ID='b',__MONOTONIC_TIMESTAMP='1500',MESSAGE='CAPTURE_TRANSIENT capture guard io_pressure')
        st=dict(Id=r.UNIT,ActiveState='failed',SubState='failed',Job='',MainPID='0',Restart='no',UnitFileState='enabled',
                Result='exit-code',ExecMainCode='1',ExecMainStatus='75',ExecMainPID='565',InvocationID=self.inv,
                ExecMainExitTimestampMonotonic='1800')
        check=lambda state,logs:r.incident(state,logs,'b',2000)
        self.assertEqual(check(st,[row]),1800)
        variants=[dict(_PID='566'),dict(_UID='x'),dict(_SYSTEMD_USER_UNIT='other'),dict(_BOOT_ID='x'),
                  dict(_SYSTEMD_INVOCATION_ID='b'*32),dict(MESSAGE='CAPTURE_TRANSIENT corrupt'),
                  dict(__MONOTONIC_TIMESTAMP='2500')]
        for v in variants:
            with self.assertRaises(RuntimeError):check(st,[dict(row,**v)])
        for rows in ([],[row,row],[row,dict(row,MESSAGE='another failure')]):
            with self.assertRaises(RuntimeError):check(st,rows)
        for k,v in [('Result','signal'),('ExecMainStatus','1'),('Job','live'),('MainPID','123')]:
            with self.assertRaises(RuntimeError):check(dict(st,**{k:v}),[row])
    def test_actual_lock_resources_and_integrity(self):
        import fcntl
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td);lock=folder/'capture.lock';lock.touch(mode=0o600)
            path=folder/'capture.sqlite3'
            with closing(sqlite3.connect(path)) as db:
                db.execute('create table frame(t,capture_ns)');db.execute('insert into frame values(100,100000000)');db.commit()
            path.chmod(0o600)
            with patch.object(r,'STATE',folder),patch.object(capture,'DB',path):
                with lock.open('rb') as fd:
                    fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                    with self.assertRaises(BlockingIOError),r.preflight():pass
                with patch.object(capture,'health',return_value=health(io=(20,0))):
                    with self.assertRaisesRegex(RuntimeError,'resource_recheck'),r.preflight():pass
                (folder/'capture-v4-fatal.json').touch()
                with self.assertRaisesRegex(RuntimeError,'fatal'),r.preflight():pass
