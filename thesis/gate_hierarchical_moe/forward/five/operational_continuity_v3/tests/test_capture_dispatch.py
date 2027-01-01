"""Walk the recorder helper through a real disposable capture database and flock."""
import fcntl,json,os,sqlite3,sys,tempfile,unittest
from contextlib import ExitStack, closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
import recover_capture as r
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_capture_recovery import record

class CaptureDispatch(unittest.TestCase):
    def setUp(self):
        stack=ExitStack()
        self.addCleanup(stack.close)
        d=Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.file=d/'capture.sqlite3';self.lock=d/'capture.lock'
        self.lock.touch(mode=0o600);self.file.touch(mode=0o600)
        with closing(sqlite3.connect(self.file)) as db, db:
            db.execute("create table frame(t integer primary key,capture_ns integer)")
            db.execute("insert into frame values(1000,1000000000)")
        inv='a'*32
        self.s=dict(Id=r.UNIT,ActiveState="failed",SubState="failed",MainPID="0",Job="",UnitFileState="enabled",
                    DropInPaths="",NeedDaemonReload="no",FragmentPath=str(r.UNITS/r.UNIT),InvocationID=inv)
        rows=[record(12,"Started "+r.UNIT+" - recorder",True),record(15,"RuntimeError: capture headroom"),
              record(20,r.UNIT+": Start request repeated too quickly.",True)]
        for row in rows:
            for k,v in row.items():
                if v=="last":row[k]=inv
        self.reserve=Mock(return_value=True)
        self.dispatch=Mock()
        stack.enter_context(patch.dict(sys.modules,{"capture":SimpleNamespace(resources=self.reserve,CAP=1000000,DB=self.file)}))
        for obj,key,value in ((r,"STATE",d),(r,"RECEIPTS",d/"attempts"),(r,"authorized",Mock()),
                            (r,"show",Mock(return_value=self.s)),(r.time,"sleep",Mock()),(r.time,"monotonic_ns",lambda:10**15),
                            (r.subprocess,"check_output",Mock(return_value="\n".join(map(json.dumps,rows)))),
                            (r.subprocess,"run",self.dispatch)):
            stack.enter_context(patch.object(obj,key,value))
    def test_one_start_and_durable_deduplication(self):
        self.assertIn("ordinary recorder start",r.recover())
        self.assertIn("duplicate",r.recover())
        self.dispatch.assert_called_once_with(["systemctl","--user","--job-mode=fail","start",r.UNIT],check=True,timeout=15)
    def test_guard_during_quiet_period(self):
        self.reserve.side_effect=[True,True,False]
        self.assertIn("held",r.recover())
        self.dispatch.assert_not_called()
    def test_busy_or_damaged_database(self):
        with self.lock.open("rb") as f:
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with self.assertRaises(BlockingIOError):r.recover()
        self.file.write_bytes(b"synthetic-damaged-header"*20)
        with self.assertRaises(sqlite3.DatabaseError):r.recover()
        self.dispatch.assert_not_called()
    def test_ownership_change_after_reservation(self):
        showing=Mock(side_effect=[self.s,self.s,dict(self.s,ActiveState="inactive")])
        with patch.object(r,"show",showing),self.assertRaises(RuntimeError):r.recover()
        self.dispatch.assert_not_called()

if __name__=="__main__":unittest.main()
