import importlib.util,json,os,socket,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'candidate-host'),str(ROOT/'tests')]
from test_admission import accounting,veto,EVENT
class Admission(unittest.TestCase):
    def test_no_quote_hold_and_verified_release(self):
        with accounting() as (w,tick,pages,models,accounts,parent):
            parent.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1);w.pid=os.getpid()
            tick(60000);pages[0]=(101,10)
            def exchange(verb,seq,t,book):
                frame=dict(verb=verb,event=EVENT,seq=seq,worker=w.identity,expires=time.monotonic_ns()+veto.TTL_NS,nonce=f'{seq:032x}')
                veto.send_frame(parent,frame)
                action,events=w.tick(t,book,lambda:t+3,True)
                reply=veto.authenticated(parent,os.getpid())
                self.assertEqual(reply['request'],frame);self.assertFalse(w.processor.journal.db.in_transaction)
                return reply,action,events
            first,_,events=exchange('block',1,60100,None)
            self.assertEqual((first['state'],first['exchange'],first['receive']),('block',None,None))
            self.assertEqual([x['event'] for x in events],['cancel_entry']*5)
            rejected,forecast,_=exchange('release',2,120000,None)
            self.assertEqual(rejected['state'],'hold');self.assertTrue(forecast['forecast_timely'])
            self.assertFalse(forecast['risk_allowed']);self.assertIsNone(w.release);self.assertIsNotNone(w.event)
            stale=dict(mid='100',exchange_ms=1000,receive_ms=1010)
            again,_,_=exchange('release',3,120100,stale);self.assertEqual(again['state'],'hold')
            t=120200;q=dict(mid='100',exchange_ms=t-10,receive_ms=t-5,bid='99',ask='101',bid_size='3',ask_size='3',id=t)
            marked,_,_=exchange('release',4,t,{**q,'capture_entry_veto':{'available_kib':42}})
            self.assertEqual(marked['state'],'hold')
            yes,_,_=exchange('release',5,120300,q);self.assertEqual(yes['state'],'release')
            self.assertFalse(w.failed);self.assertIsNotNone(w.event)
            veto.send_frame(parent,dict(resume=yes['request']));tick(120400)
            self.assertIsNone(w.event);self.assertFalse(w.failed)
    def test_first_predicate_survives_drain(self):
        with accounting() as (w,tick,pages,*_):
            pages[0]=(101,10);tick(60000);pages[0]=(102,10);tick(60100)
            self.assertTrue(w.failed and w.processor.draining)
            f=w.first_failure.copy()
            self.assertEqual((f['stage'],f['predicate'],f['change']),('pre_step','additional worker swap event',[[101,10],[102,10]]))
            w.fail('later',RuntimeError('other'));self.assertEqual(f,w.first_failure)
    def test_pending_or_uncommitted_ack_cannot_authorize(self):
        with accounting() as (w,tick,pages,models,accounts,parent):
            from unittest.mock import patch
            from test_admission import Wire
            bad=veto.Parent.exchange
            def reject(p,verb,event):
                p.committed_veto=lambda *_:False
                return bad(p,verb,event)
            with patch.object(veto.Parent,'exchange',reject),self.assertRaisesRegex(RuntimeError,'durable entry veto'):
                Wire().exchange('matched')

    def test_expired_unknown_and_regression_never_reclassified(self):
        with accounting() as (w,tick,pages,*_):
            pages[0]=(99,10);tick(60000)
            self.assertTrue(w.failed);self.assertEqual(w.first_failure['predicate'],'regressing worker swap counters')

class Classifier(unittest.TestCase):
    def setUp(self):
        spec=importlib.util.spec_from_file_location('fixture_paper_recovery',ROOT/'recover.next.py')
        self.r=importlib.util.module_from_spec(spec);sys.modules[spec.name]=self.r;spec.loader.exec_module(self.r)
        self.inv='a'*32;self.sid='b'*32;unit=self.r.c.UNIT
        self.f=dict(worker=[321,999,self.sid],change=[[11,20],[12,20]],event=[[10,20],[11,20]],slot=12200,stage='pre_step',predicate='additional worker swap event',error='RuntimeError',monotonic_ns=155000)
        self.start=dict(_COMM='systemd',USER_UNIT=unit,USER_INVOCATION_ID=self.inv,_BOOT_ID='boot',__MONOTONIC_TIMESTAMP='100',MESSAGE='Started '+unit)
        self.w=dict(_SYSTEMD_USER_UNIT=unit,_SYSTEMD_INVOCATION_ID=self.inv,_BOOT_ID='boot',_UID=str(os.getuid()),_PID='321',__MONOTONIC_TIMESTAMP='200')
        self.parent=dict(self.w,_PID='999',__MONOTONIC_TIMESTAMP='201',MESSAGE='RuntimeError: successor exited with a failure')
        self.denial=dict(self.start,__MONOTONIC_TIMESTAMP='210',MESSAGE=unit+': Start request repeated too quickly.')
    def match(self,**change):
        msg='RuntimeError: clean admission drain '+json.dumps(dict(self.f,**change))
        return self.r.repeat_failure([self.start,dict(self.w,MESSAGE=msg),self.parent,self.denial],self.inv,250)
    def test_corroboration_required(self):
        e=self.match();self.assertIsNotNone(e)
        clean=dict(actor='worker',action='clean',session=self.sid,pid=321,start_ticks=999,boot='boot',checkpoint=12300,mono_ns=190000)
        ev=dict(clean,action='entries_prohibited',phase='admission',predicate=['additional_swap_event'],previous_pages=[11,20],current_pages=[12,20],mono_ns=155000,first_failure=self.f)
        self.assertEqual(self.r.corroborate(e,[ev,clean],self.sid),12300)
        for rows in ([clean],[ev],[clean,dict(ev,pid=123)],[clean,dict(ev,current_pages=[13,20])],[ev,clean,clean]):
            with self.assertRaises(RuntimeError):self.r.corroborate(e,rows,self.sid)
    def test_unknown_or_postcommit_not_eligible(self):
        for bad in [dict(stage='post_commit'),dict(change=[[11,20],[10,21]]),dict(change=[[1,2],[1,2]]),dict(worker=[400,999,self.sid]),dict(predicate='unconfirmed swap event'),dict(monotonic_ns=1500)]:
            self.assertIsNone(self.match(**bad))
    def test_confirmed_worker_followed_only_by_known_prelaunch_scan_failure(self):
        later='c'*32
        w=dict(self.w,MESSAGE='RuntimeError: clean admission drain '+json.dumps(self.f))
        s=dict(self.start,USER_INVOCATION_ID=later,__MONOTONIC_TIMESTAMP='220')
        deny=dict(self.denial,USER_INVOCATION_ID=later,__MONOTONIC_TIMESTAMP='245')
        head=[self.start,w,self.parent,s]
        tail=[dict(self.w,_SYSTEMD_INVOCATION_ID=later,_PID='800',__MONOTONIC_TIMESTAMP=str(t),MESSAGE=msg)
              for t,msg in ((221,'self.frozen()'),(222,'matching_writers(PUBLISHER'),(230,"PermissionError: [Errno 13] Permission denied: '/proc/123/cwd'"))]
        match=lambda rows:self.r.repeat_failure(rows,later,250)
        self.assertEqual(match(head+tail+[deny])['origin'],self.inv)
        for key,val in (('MESSAGE','ValueError: unknown'),('_UID','0'),('_PID','888')):
            self.assertIsNone(match(head+tail[:-1]+[dict(tail[-1],**{key:val}),deny]))
        self.assertIsNone(match(head+tail+[dict(tail[-1],MESSAGE='{}'),deny]))
