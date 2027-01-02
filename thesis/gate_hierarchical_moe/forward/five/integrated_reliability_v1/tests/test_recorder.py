import asyncio,fcntl,os,json,sqlite3,tempfile,time,unittest,sys
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from support import capture as c,health,Feed,ROOT

class Guard(unittest.TestCase):
    def gate(self):
        g=c.PublicationGate();self.assertEqual(g.update(health(),1,True),'allow');return g
    def test_both_observed_soft_failures_and_quiet(self):
        for s in (health(4175092,io=(5,1)),health(4175092,memory=(1,.5)),health(io=(19.9,4.9)),health(memory=(4.9,.99))):
            g=self.gate();self.assertEqual(g.update(s,1.3,True),'veto')
            for n in range(2,8):self.assertEqual(g.update(health(),n,True),'veto')
            self.assertEqual(g.update(health(),8,True),'allow')
    def test_swap(self):
        g=self.gate();v=health(swap=(1+32768//os.sysconf('SC_PAGE_SIZE'),1))
        self.assertEqual(g.update(v,1.3,True),'veto')
        with self.assertRaisesRegex(RuntimeError,'guard swap'):g.update(health(swap=(v['swap'][0]+1,1)),1.6,True)
        for swap in ((40,1),(1,2),(0,1)):
            with self.assertRaisesRegex(RuntimeError,'swap'):self.gate().update(health(swap=swap),1.3,True)
    def test_hard_limits(self):
        for s in (health(2*1024**2-1),health(memory=(5,0)),health(memory=(0,1)),health(io=(0,5)),health(io=(20,0)),
                  health(free=c.RESERVE+32*1024**2-1),health(store=c.CAP-8*1024**2+1)):
            with self.assertRaises(RuntimeError):self.gate().update(s,1.3,True)
    def test_bounded_sink_hold(self):
        g=self.gate()
        self.assertEqual(g.update(health(),1.3,False),'pause')
        self.assertEqual(g.update(health(),1.6,False,False),'pause')
        self.assertEqual(g.update(health(),1.9,False,True),'rejoin')
        self.assertEqual(g.update(health(),2.2,True,True),'veto')
        g=self.gate();g.update(health(),1.3,False)
        with self.assertRaisesRegex(RuntimeError,'sink_health'):g.update(health(),3.4,False,True)
    def test_write_floor_and_critical_during_pause(self):
        g=self.gate();self.assertEqual(g.update(health(3801360),1.3,True),'pause')
        with self.assertRaisesRegex(RuntimeError,'memory_floor'):g.update(health(2*1024**2-1),1.6,False)
        g=self.gate();g.update(health(),1.3,False)
        with self.assertRaisesRegex(RuntimeError,'io_pressure'):g.update(health(io=(20,0)),1.6,False)
    def test_repeated_or_persistent_low_memory(self):
        g=self.gate();low=health(4175092)
        for i in range(10):self.assertEqual(g.update(low,1.3+i*.5,True),'veto')
        self.assertEqual(g.update(low,6.3,True),'pause')
        g=self.gate();g.update(low,1.3,True);g.update(health(),1.6,True)
        self.assertEqual(g.update(low,1.9,True),'pause')
    def test_counter_and_scheduling_uncertainty(self):
        for s in (health(swap=(1,)),health(swap=(-1,1)),health(swap=(None,1))):
            with self.assertRaises(RuntimeError):self.gate().update(s,1.3,True)
        with self.assertRaisesRegex(RuntimeError,'sink_health'):self.gate().update(health(io=(6,1)),3,True)

class Persistence(unittest.TestCase):
    def test_marked_books_cancel_entries_and_preserve_exit(self):
        async def run(path):
            loop=asyncio.get_running_loop();start=loop.time();stop=asyncio.Event()
            def meter(*_):
                return health(4175092,io=(6,1)) if .8<loop.time()-start<2 else health()
            loop.call_later(9,stop.set)
            await c.record(Feed(),path,stop,guard=lambda *_:True,meter=meter)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'capture.sqlite3';asyncio.run(run(p))
            with closing(sqlite3.connect(p)) as db:
                rows=[(t,json.loads(raw)) for t,raw in db.execute('select t,quote from frame where quote is not null order by t')]
                self.assertEqual(db.execute('pragma integrity_check').fetchall(),[('ok',)])
            marked=[(t,q) for t,q in rows if q.get('capture_entry_veto')]
            self.assertGreater(marked[-1][0]-marked[0][0],6000)
            self.assertTrue(all(q['exchange_ms']<=q['receive_ms']<=t<=q['exchange_ms']+2000 for t,q in rows))
            self.assertFalse(rows[-1][1].get('capture_entry_veto'))
            # Exercise the unchanged paper admission adapter with the exact persisted veto.
            from test_admission import accounting
            with accounting() as (f,tick,pages,model,accounts,sock):
                tick(60000)
                def replay(t,row):
                    real_t,book=row
                    q=dict(book,exchange_ms=t-(real_t-book['exchange_ms']),receive_ms=t-(real_t-book['receive_ms']))
                    return f.tick(t,q,lambda:t+3,True)
                _,events=replay(60100,marked[0])
                self.assertEqual([e['event'] for e in events],['cancel_entry']*5)
                decision,_=replay(120000,marked[1]);self.assertEqual(len(decision['predictions']),5)
                self.assertFalse(decision['risk_allowed'])
                tick(180000);tick(180100)
                _,hits=replay(180200,marked[2]);_,exits=replay(180300,marked[3])
                self.assertEqual([e['event'] for e in hits],['exit_signal']*5)
                self.assertEqual([e['event'] for e in exits],['exit']*5)
                self.assertTrue(all(a.pending_side==0 for a in accounts.values()))
    def test_interrupted_sink_backpressure_preserves_real_rejoin(self):
        async def run(path):
            loop=asyncio.get_running_loop();start=loop.time();stop=asyncio.Event()
            # Hold one real SQLite writer transaction until the candidate detects a stalled commit.
            async def block():
                await asyncio.sleep(.8)
                with closing(sqlite3.connect(path,isolation_level=None)) as db:
                    db.execute('begin immediate');await asyncio.sleep(.72);db.rollback()
            work=asyncio.create_task(block());loop.call_later(3.2,stop.set)
            await c.record(Feed(),path,stop,guard=lambda *_:True,meter=lambda *_:health());await work
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'capture.sqlite3';asyncio.run(run(p))
            with closing(sqlite3.connect(p)) as db:
                rows=db.execute('select t,quote from frame where quote is not null order by t').fetchall()
                notes=[json.loads(b) for _,b in rows if 'capture_pause' in json.loads(b)]
                self.assertEqual(len(notes),1)
                q=notes[0];note=q['capture_pause']
                self.assertEqual(note['reason'],'sink_backpressure')
                self.assertGreaterEqual(q['receive_ms'],note['rejoin_ms'])
                self.assertTrue(q['capture_entry_veto'])
                self.assertFalse(db.execute('select 1 from frame where t>=? and t<? limit 1',(note['first_slot'],note['rejoin_ms'])).fetchone())
    def test_fatal_latch_ownership_and_corruption(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td);p=folder/'capture.sqlite3';lock=folder/'capture.lock'
            lock.touch(mode=0o600);p.write_bytes(b'broken');p.chmod(0o600)
            with lock.open('rb') as fd:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                with self.assertRaises(BlockingIOError):c.run_verified(lambda _:None,folder,p)
            with self.assertRaises(sqlite3.DatabaseError):c.run_verified(lambda _:None,folder,p)
            with self.assertRaisesRegex(RuntimeError,'unresolved'):c.run_verified(lambda _:None,folder,p)
            self.assertEqual(p.read_bytes(),b'broken')
    def test_unknown_reader_exception_stops_collection(self):
        class Broken(Feed):
            async def recv(self):raise AttributeError('fixture unknown')
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'capture.sqlite3'
            with self.assertRaisesRegex(RuntimeError,'event log failed'):
                asyncio.run(c.record(Broken(),p,guard=lambda *_:True,meter=lambda *_:health()))
