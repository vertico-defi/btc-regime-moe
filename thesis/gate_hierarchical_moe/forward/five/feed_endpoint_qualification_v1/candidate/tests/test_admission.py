"""Contract tests on inherited Linux sockets, real account steps and SQLite commits."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import select
import socket
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
import zlib

HERE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(HERE/'candidate-host'),str(HERE.parent/'recovery')]
import veto

SID='disposable-session'
EVENT=[[100,10],[101,10]]

class Wire(unittest.TestCase):
    def exchange(self,case):
        a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        b.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        gate=tempfile.TemporaryFile()
        pid=os.fork()
        if pid==0:
            try:
                a.close()
                r=veto.authenticated(b,os.getppid())
                if case in ('late','absent'):time.sleep(.55)
                if case=='absent':os._exit(0)
                now=time.time_ns()//1000000
                reply=dict(request=r,state=r['verb'],slot=now//100*100,exchange=now//100*100-1,receive=now//100*100)
                if case=='other event':r['event'][1][0]+=1
                if case=='other session':r['worker'][2]+='x'
                if case=='old sequence':r['seq']-=1
                if case=='old nonce':r['nonce']='0'*32
                if case=='old feed':reply['exchange']-=2100
                if case=='future receipt':reply['receive']+=500
                if case=='other pid':
                    child=os.fork()
                    if child==0:
                        veto.send_frame(b,reply)
                        os._exit(0)
                    os.waitpid(child,0)
                else:
                    veto.send_frame(b,reply)
                if case=='duplicate':veto.send_frame(b,reply)
                select.select([b],[],[],1)
            except (OSError,ValueError,RuntimeError):pass
            finally:os._exit(0)
        b.close()
        try:
            parent=veto.Parent(a,pid,veto.ticks(pid),lambda:SID,gate.fileno(),lambda sid,t:sid==SID)
            parent.exchange('block',EVENT)
            if case=='duplicate':
                # A duplicate arriving after receipt must also fail the next exchange.
                select.select([a],[],[],.3)
                parent.exchange('hold',EVENT)
        finally:
            a.close()
            os.waitpid(pid,0)
            gate.close()
    def test_matched(self):self.exchange('matched')
    def test_parent_does_not_tolerate_busy_entry_commit(self):
        import fcntl
        with channel() as (a,b), tempfile.TemporaryFile() as gate:
            rd,wr=os.pipe()
            pid=os.fork()
            if pid==0:
                try:
                    a.close()
                    os.close(rd)
                    fcntl.lockf(gate,fcntl.LOCK_EX)
                    os.write(wr,b'1')
                    select.select([b],[],[],1)
                finally:os._exit(0)
            os.close(wr)
            try:
                self.assertEqual(os.read(rd,1),b'1')
                parent=veto.Parent(a,pid,veto.ticks(pid),lambda:SID,gate.fileno(),lambda sid,t:sid==SID)
                with self.assertRaises(BlockingIOError):parent.exchange('block',EVENT)
            finally:
                os.close(rd)
                a.close()
                os.waitpid(pid,0)
    def test_denials(self):
        for case in ('absent','late','other event','other session','other pid','old nonce','old sequence','old feed','future receipt','duplicate'):
            with self.subTest(case=case),self.assertRaises((RuntimeError,ConnectionError)):
                self.exchange(case)


@contextmanager
def accounting():
    root=HERE.parents[2]/'experiments'
    sys.path[:0]=[str(root/'gate_moe_forward_five/src'),str(root/'gate_moe_forward_expanded/src')]
    import production_journal
    from production_cohort_journal import CohortJournal
    from cohort_engine import CohortEngine
    from account import Account
    from active_processor import ActiveProcessor
    roster=['VOL','NET','FIX','GATE','REG']
    class Models:
        def infer(self,row):
            if self.hook:self.hook()
            return dict(predictions={k:dict(call=1) for k in roster},state=[1.,0,0,0,0,0],state_reset=False)
        hook=None
    with tempfile.TemporaryDirectory() as td:
        old=production_journal.ROOT
        production_journal.ROOT=Path(td)
        try:
            j=CohortJournal(Path(td)/'production/disposable',dict(schema='five_production_v1',roster=roster),'production')
        finally:production_journal.ROOT=old
        with channel() as (a,b), tempfile.TemporaryFile() as gate:
            try:
                m=Models()
                e=CohortEngine(m,[0]*3,[1]*3)
                e.cohorts['five']=dict(t0=0,roster=roster,accounts={k:Account() for k in roster})
                e.clock=SimpleNamespace(tick=lambda t,q: {'timestamp_ms':t} if t%60000==0 else None)
                j.start_session()
                p=ActiveProcessor.__new__(ActiveProcessor)
                p.engine,p.journal,p.failed,p.draining=e,j,False,False
                pages=[(100,10)]
                fence=veto.Worker(b,p,gate.fileno(),lambda:pages[0])
                def tick(t,price=100):
                    q=dict(mid=str(price),exchange_ms=t,receive_ms=t,id=t,bid=str(price-1),ask=str(price+1),bid_size='2',ask_size='3')
                    return fence.tick(t,q,lambda:t+2,True)
                tick(59900)
                yield fence,tick,pages,m,e.cohorts['five']['accounts'],a
            finally:j.close()


@contextmanager
def channel():
    a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    with a,b:yield a,b


class Accounting(unittest.TestCase):
    def test_startup_cannot_inherit_quiet_credit(self):
        from unittest.mock import patch
        with accounting() as (f,*_),patch.object(veto.time,'monotonic') as clock:
            for stamp,alert,expected in [(1,[],False),(3,[],False),(4,['swap_activity'],False),
                (5,[],False),(7,[],False),(7,[],False),(9,[],False),(10.999,[],False),(11,[],True)]:
                clock.return_value=stamp
                self.assertEqual(f.startup_ready(dict(updated_monotonic=stamp,alerts=alert,draining=False)),expected)

    def test_pending_signal_cancelled_in_same_checkpoint(self):
        with accounting() as (f,tick,pages,m,accounts,a):
            tick(60000)
            pages[0]=(101,10)
            action,events=tick(60100)
            self.assertEqual(len(events),5)
            self.assertEqual({e['event'] for e in events},{'cancel_entry'})
            checkpoint=json.loads(zlib.decompress(f.processor.journal.get('checkpoint')))
            self.assertTrue(all(not v['position'] and not v['pending_side'] and v['cash']==10000 for v in checkpoint['accounts'].values()))
            self.assertFalse(f.processor.journal.db.in_transaction)
    def test_event_during_inference_removes_provisional_intents(self):
        with accounting() as (f,tick,pages,m,accounts,a):
            m.hook=lambda:pages.__setitem__(0,(101,10))
            action,events=tick(60000)
            self.assertFalse(action['risk_allowed'])
            self.assertEqual(len(action['predictions']),5)
            self.assertFalse(events)
            self.assertTrue(all(not a.pending_side for a in accounts.values()))
    def test_event_during_pending_fill(self):
        with accounting() as (f,tick,pages,m,accounts,a):
            tick(60000)
            reads=iter(((100,10),(101,10)))
            f.read=lambda:next(reads)
            _,events=tick(60100)
            self.assertEqual([e['event'] for e in events],['cancel_entry']*5)
            self.assertTrue(all(a.position==a.pending_side==0 for a in accounts.values()))
    def test_irreversible_commit_overlap_fails_closed(self):
        with accounting() as (f,tick,pages,m,accounts,a):
            tick(60000)
            reads=iter(((100,10),(100,10),(101,10)))
            f.read=lambda:next(reads)
            _,events=tick(60100)
            self.assertEqual([e['event'] for e in events],['entry']*5)
            self.assertTrue(f.failed and f.processor.draining)
            self.assertTrue(all(a.position==1 for a in accounts.values()))
    def test_exposed_accounts_exit_under_veto(self):
        with accounting() as (f,tick,pages,m,accounts,a):
            tick(60000)
            tick(60100)
            pages[0]=(101,10)
            _,signal=tick(60200,101)
            _,exit=tick(60300,102)
            self.assertEqual([e['event'] for e in signal],['exit_signal']*5)
            self.assertEqual([e['event'] for e in exit],['exit']*5)
            self.assertTrue(all(a.position==0 and a.cash==10200 and a.trades==1 for a in accounts.values()))
    def test_exit_horizon_and_quote_gap_under_veto(self):
        for path in ('timeout','missing'):
            with self.subTest(path=path),accounting() as (f,tick,pages,m,accounts,a):
                tick(60000)
                tick(60100)
                pages[0]=(101,10)
                if path=='timeout':
                    # Keep every elapsed slot and the original ten-minute expiry.
                    for t in range(60200,660100,100):
                        tick(t)
                    _,signalled=tick(660100)
                    self.assertTrue(all(e['reason']=='timeout' for e in signalled))
                    _,closed=tick(660200)
                else:
                    _,gap=f.tick(60200,None,lambda:60202,False)
                    self.assertEqual([e['event'] for e in gap],['gap_start']*5)
                    _,closed=tick(60300)
                self.assertEqual([e['event'] for e in closed],['exit']*5)
                self.assertTrue(all(not a.position and a.trades==1 and a.cash==10000 for a in accounts.values()))

    def test_capture_veto_preserves_exits_and_cancels_pending(self):
        def marked(f,t,p):
            q=dict(mid=str(p),exchange_ms=t,receive_ms=t,id=t,bid=str(p-1),ask=str(p+1),bid_size='2',ask_size='3',capture_entry_veto={'available_kib':4175092})
            return f.tick(t,q,lambda:t+3,True)
        with accounting() as (f,tick,pages,m,accounts,a):
            tick(60000)
            _,events=marked(f,60100,100)
            self.assertTrue(all(x.position==0 and x.pending_side==0 for x in accounts.values()))
            self.assertEqual([x['event'] for x in events],['cancel_entry']*5)
            decision,events=marked(f,120000,100)
            self.assertFalse(decision['risk_allowed']);self.assertFalse(decision['on_time'])
            self.assertEqual(len(decision['predictions']),5)
            tick(180000);tick(180100)
            _,hits=marked(f,180200,101);_,exits=marked(f,180300,102)
            self.assertEqual([x['event'] for x in hits],['exit_signal']*5)
            self.assertEqual([x['event'] for x in exits],['exit']*5)
            self.assertTrue(all(x.cash==10200 for x in accounts.values()))

    def test_release_requires_fresh_confirmation_after_durable_ack(self):
        for fault in ('missing','wrong session','delayed','duplicate block','valid'):
            with self.subTest(fault=fault),accounting() as (f,tick,pages,m,accounts,a):
                # Exercise the receiver with both test endpoints in this process.
                # Wire tests separately enforce real parent and child credentials.
                f.pid=os.getpid()
                a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
                pages[0]=(101,10)
                def command(verb,seq,at):
                    frame=dict(verb=verb,event=EVENT,seq=seq,worker=f.identity,
                               expires=time.monotonic_ns()+veto.TTL_NS,nonce=f"{seq:032x}")
                    veto.send_frame(a,frame)
                    tick(at)
                    reply=veto.authenticated(a,os.getpid())
                    self.assertEqual(reply['request'],frame)
                    self.assertFalse(f.processor.journal.db.in_transaction)
                    return frame
                first=command('block',1,60000)
                final=command('release',2,60100)
                if fault=='wrong session':
                    veto.send_frame(a,{'resume':dict(final,worker=[1,2,'other'])})
                if fault=='duplicate block':veto.send_frame(a,first)
                if fault=='valid':veto.send_frame(a,{'resume':final})
                if fault=='delayed':
                    time.sleep(veto.TTL_NS/1e9+.01)
                    veto.send_frame(a,{'resume':final})
                action,_=tick(120000)
                self.assertEqual(action['risk_allowed'],fault=='valid')
                self.assertEqual(f.failed,fault in ('wrong session','duplicate block','delayed'))
                self.assertTrue(all(bool(acct.pending_side)==(fault=='valid') for acct in accounts.values()))

    def test_commit_failure_never_acknowledges(self):
        with accounting() as (f,tick,pages,m,accounts,a):
            tick(60000)
            pages[0]=(101,10)
            def fail(*args):raise OSError('fixture commit failed')
            f.processor.journal.record_cohort=fail
            with self.assertRaises(OSError):tick(60100)
            self.assertTrue(f.processor.failed)
            self.assertFalse(select.select([a],[],[],0)[0])


if __name__=='__main__':unittest.main()
