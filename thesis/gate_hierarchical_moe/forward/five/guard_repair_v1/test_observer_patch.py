"""Small offline regression suite. No trading code, main service, or production endpoints."""
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import build
import telemetry as tx
import receiver as rx

IDENT=dict(pid=os.getpid(),start_ticks=1,session_id='synthetic')
BOOT='b'*32
ENTRY='''def synthetic(lifecycle, changes, require, tick, t):
    for _ in [0]:
        if True:
            require(lifecycle.assert_owner() is True, "lost original writer lease")
            tick()
'''

def require(ok,msg):
    if not ok:
        raise RuntimeError(msg)

def invoke(owner,changes,tick):
    scope={}
    exec(compile(build.instrument_lease(ENTRY),'synthetic_owner','exec'),scope)
    scope['synthetic'](SimpleNamespace(assert_owner=owner),changes,require,tick,100)

def packet(**changes):
    base=dict(schema=tx.VERSION,boot=BOOT,invocation='a'*32,pid=os.getpid(),
              actor='worker',session='fixture',start_ticks=12,sequence=3,
              predicate=['writer_lease_lost'],mono_ns=time.monotonic_ns(),utc_ms=100)
    base.update(changes)
    return base

class Lease(unittest.TestCase):
    def setUp(self):
        self.changes=tx.Changes()
        self.tick=Mock()
        self.rows=[]
        self.enterContext(patch.dict(os.environ,{'INVOCATION_ID':'d'*32}))
        self.send=self.enterContext(patch.object(tx,'deliver',side_effect=lambda row:self.rows.append(row) or True))

    def failcase(self,owner,kind,checkpoint=None):
        with self.assertRaises(RuntimeError) as err:
            invoke(owner,self.changes,self.tick)
        owner.assert_called_once_with()
        self.tick.assert_not_called()
        self.send.assert_not_called()
        self.changes.finish(IDENT,False,checkpoint)
        self.assertEqual(self.rows[0]['predicate'],[kind])
        self.assertEqual(self.rows[0]['phase'],'ownership')
        self.assertEqual(self.rows[-1]['predicate'],['worker_exception'])
        self.assertIsNone(self.rows[-1]['checkpoint'])
        self.assertEqual(len({r['sequence'] for r in self.rows}),len(self.rows))
        self.assertNotIn('private diagnostic text',json.dumps(self.rows))
        return err.exception

    def test_owner_returned_true(self):
        owner=Mock(return_value=True)
        invoke(owner,self.changes,self.tick)
        owner.assert_called_once_with()
        self.tick.assert_called_once_with()
        self.changes.finish(IDENT,True,100)
        self.assertEqual(len(self.rows),1)
        self.assertEqual(self.rows[0]['checkpoint'],100)

    def test_owner_returned_false(self):
        e=self.failcase(Mock(return_value=False),'writer_lease_lost',123)
        self.assertEqual(str(e),'lost original writer lease')

    def test_owner_raised(self):
        ex=RuntimeError('private diagnostic text')
        self.assertIs(self.failcase(Mock(side_effect=ex),'writer_lease_check_raised'),ex)

    def test_truthy_not_boolean(self):
        self.failcase(Mock(return_value=1),'writer_lease_lost')

    def test_transition_cap(self):
        for i in range(tx.MAX_CHANGES+1):
            self.changes.note(['parent_stop' if i%2 else 'resource_drain'],0,0,
                              {'updated_monotonic':time.monotonic()},None)
        self.failcase(Mock(return_value=False),'writer_lease_lost')
        self.assertEqual(self.rows[0]['sequence'],tx.MAX_CHANGES+1)
        self.assertEqual(self.rows[-1]['overflow'],1)
        self.assertEqual(len(self.rows),tx.MAX_CHANGES+2)

    def test_diagnostic_exception(self):
        self.send.side_effect=OSError('synthetic sink failure')
        with self.assertRaisesRegex(RuntimeError,'lost original writer lease'):
            try:
                invoke(Mock(return_value=False),self.changes,self.tick)
            finally:
                self.changes.finish(IDENT,False,None)
        self.tick.assert_not_called()

    def test_changed_anchor_rejected(self):
        with self.assertRaises(ValueError):
            build.instrument_lease(ENTRY.replace('assert_owner','different'))
        with self.assertRaises(ValueError):
            build.instrument_lease(ENTRY+ENTRY)

class Receiver(unittest.TestCase):
    def setUp(self):
        self.stream=io.BytesIO()
        self.idx=rx.Evidence(self.stream)
        self.a=packet()
        self.b={**self.a,'predicate':['writer_lease_check_raised']}

    def test_duplicate_order_and_sticky_conflict(self):
        for order in [(self.a,self.b),(self.b,self.a)]:
            f=io.BytesIO()
            x=rx.Evidence(f)
            self.assertEqual(x.append_validated(order[0]),'recorded')
            self.assertEqual(x.append_validated(dict(reversed(list(order[0].items())))),'duplicate')
            self.assertEqual(x.append_validated(order[1]),'conflict')
            y=rx.Evidence(f)
            self.assertEqual(y.append_validated(order[0]),'conflict')
            self.assertEqual(y.summary()['retained_variants'],2)
            self.assertEqual(y.uncontested(),{})
            self.assertEqual(len(y.conflict_keys()),1)

    def test_repeated_key_identity_changes(self):
        self.idx.append_validated(self.a)
        for diff in ({'pid':os.getpid()+10},{'start_ticks':13},{'session':'other'}):
            self.assertEqual(self.idx.append_validated({**self.a,**diff}),'conflict')
        self.assertFalse(self.idx.uncontested())

    def test_different_actors_and_scopes(self):
        for diff in ({},{'boot':'a'*32},{'invocation':'b'*32},{'actor':'parent'},{'sequence':1}):
            self.assertEqual(self.idx.append_validated({**self.a,**diff}),'recorded')
        self.assertEqual(len(self.idx.uncontested()),5)

    def test_credentialled_datagrams(self):
        a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_DGRAM)
        self.addCleanup(a.close)
        self.addCleanup(b.close)
        b.settimeout(1)
        b.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        for d,kind in [(self.a,'recorded'),(self.a,'duplicate'),(self.b,'conflict'),
                       ({**self.a,'pid':os.getpid()+123},'rejected')]:
            a.send(json.dumps(d).encode())
            self.assertEqual(rx.receive_one(b,self.idx,BOOT),kind)

    def test_malformed_stale_truncated(self):
        raw=json.dumps(self.a).encode()
        for data in [raw[:-1],b'{"pid":1,'+raw[1:],b'x'*(tx.CAP+1),b'[]',b'{"x":1e9999,'+raw[1:]]:
            self.assertIsNone(rx.accept(data,os.getuid(),0,time.monotonic_ns(),BOOT))
        for user,flag,age in [(os.getuid(),socket.MSG_TRUNC,0),(os.getuid(),0,700_000_000_000),(-1,0,0)]:
            self.assertIsNone(rx.accept(raw,user,flag,time.monotonic_ns()+age,BOOT))

    def test_producer_receiver_via_private_socketpair(self):
        boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
        sender,sock=socket.socketpair(socket.AF_UNIX,socket.SOCK_DGRAM)
        self.addCleanup(sender.close)
        self.addCleanup(sock.close)
        sock.settimeout(1)
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        def local_delivery(row):
            # No named socket. Kali must also test the real delivery endpoint.
            data=json.dumps(row,separators=(',',':'),allow_nan=False).encode()
            return sender.send(data,socket.MSG_DONTWAIT)==len(data)
        with patch.object(tx,'deliver',side_effect=local_delivery),patch.dict(os.environ,{'INVOCATION_ID':'d'*32}):
            for ok,reason in [(False,'writer_lease_lost'),(RuntimeError('synthetic'),'writer_lease_check_raised')]:
                fresh=rx.Evidence(io.BytesIO())
                changes=tx.Changes()
                owner=Mock(return_value=ok) if ok is False else Mock(side_effect=ok)
                with self.assertRaises(RuntimeError):
                    invoke(owner,changes,Mock())
                changes.finish(IDENT,False,None)
                for _ in range(2):
                    self.assertEqual(rx.receive_one(sock,fresh,boot),'recorded')
                rows=sorted(fresh.uncontested().values(),key=lambda d:d['sequence'])
                self.assertEqual([x['predicate'] for x in rows],[[reason],['worker_exception']])
                self.assertIsNone(rows[1]['checkpoint'])

    def test_partial_tail_rejected_without_append(self):
        self.idx.append_validated(self.a)
        before=self.stream.getvalue()+b'{"schema":'
        truncated=io.BytesIO(before)
        with self.assertRaises(ValueError):rx.Evidence(truncated)
        self.assertEqual(truncated.getvalue(),before)

    def test_storage_limit(self):
        with patch.object(rx,'LIMIT',10):
            with self.assertRaises(ValueError):self.idx.append_validated(self.a)
            self.assertEqual(self.stream.getvalue(),b'')

    def test_closed_file_audit(self):
        with tempfile.TemporaryDirectory() as name:
            folder=Path(name)
            with rx.open_sink(folder,readonly=False) as out:
                x=rx.Evidence(out)
                x.append_validated(self.a)
                x.append_validated(self.b)
            with rx.open_sink(folder,readonly=False) as out:
                x=rx.Evidence(out)
                self.assertEqual(x.append_validated(self.b),'conflict')
            cmd=[sys.executable,'-I','-B',str(ROOT/'receiver.py'),'--audit',name]
            run=subprocess.run(cmd,capture_output=True,timeout=10)
            self.assertEqual(run.returncode,2,run.stderr)
            self.assertEqual(json.loads(run.stdout)['conflicted_keys'],1)

if __name__=='__main__':
    unittest.main(verbosity=2)
