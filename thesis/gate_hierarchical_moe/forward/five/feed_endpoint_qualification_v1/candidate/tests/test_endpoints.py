from contextlib import closing
from pathlib import Path
import copy,hashlib,json,math,sqlite3,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'candidate-host'),str(ROOT.parent/'eligibility24_20261231')]
from common import paths
paths()
import auxiliary
from endpoint_clock import EndpointClock,feature_row
from features import Clock
from compare import endpoint_row,identical

def q(t,i=0):
    from decimal import Decimal
    base=Decimal(100)+Decimal(i%9)/100
    return dict(bid=str(base),ask=str(base+1),mid=str(base+Decimal('.5')),bid_size='3',ask_size='4',id=i,exchange_ms=t,receive_ms=t)

class Endpoints(unittest.TestCase):
    def test_intermediate_gaps_do_not_erase_complete_inputs(self):
        import numpy as np
        mean,std=np.zeros(3),np.ones(3)
        with closing(sqlite3.connect(':memory:')) as db:
            clock=EndpointClock(mean,std,db,'owner');row=None
            for i in range(31):
                t=(i+1)*60000;book=q(t,i);clock.frames={t:(('gen',0),book,0,0)}
                row=clock.tick(t,None)
            self.assertIsNotNone(row);self.assertEqual(clock.strict,0)
            model=type('M',(),{'reference':type('R',(),{'head':{42:(mean,std)}})})()
            pair=[tuple(float(b[n]) for n in ('bid','bid_size','ask','ask_size')) for _,b in list(clock.window)[-2:][::-1]]
            ref=endpoint_row(t,[float(b['mid']) for _,b in clock.window],pair,model)
            self.assertTrue(identical(row,ref));self.assertEqual(clock.provenance['max_age_ms'],0)
            t+=60000;clock.frames={t:(('new',0),q(t),0,0)}
            self.assertIsNone(clock.tick(t,None))
    def test_missing_origin_and_future_or_stale_book(self):
        with closing(sqlite3.connect(':memory:')) as db:
            c=EndpointClock([0]*3,[1]*3,db,'s')
            for i in range(31):
                t=(i+1)*60000;c.frames={} if i==12 else {t:(('s',0),q(t,i),0,0)}
                self.assertIsNone(c.tick(t,None))
            for shift in (-2100,1):
                with self.assertRaises(ValueError):c.endpoint(t+60000,(('s',0),q(t+60000+shift),0,0))
    def test_feature_use_requires_same_contiguous_epoch(self):
        t=60000;book=q(t-3400)
        rows={s:(('a',1),book if s==t-3400 else None,0,0) for s in range(t-3400,t+1,100)}
        self.assertEqual(auxiliary.checkpoint_input(rows,t),('a',book))
        changed=rows.copy();changed[t-500]=(('a',0),None,0,0)
        self.assertEqual(auxiliary.checkpoint_input(changed,t),('a',None))
        del rows[t-300];self.assertEqual(auxiliary.checkpoint_input(rows,t),('a',None))
        self.assertEqual(auxiliary.checkpoint_input(rows,t+100),(None,None))
    def test_bounded_resume_and_integrity(self):
        with closing(sqlite3.connect(':memory:')) as db:
            auxiliary.ledger(db)
            for i in range(35):auxiliary.put(db,dict(t=i*60000))
            self.assertEqual(len(auxiliary.recent(db)),31)
            db.execute("update observation set digest='wrong' where t=240000")
            with self.assertRaisesRegex(RuntimeError,'invalid retained'):auxiliary.recent(db)
    def test_deferred_gate_cancels_pending_even_with_fresh_mark(self):
        from test_admission import accounting
        with accounting() as (w,tick,pages,models,accounts,parent):
            for a in accounts.values():a.pending_side=1
            t=60000
            action,events=w.tick(t,q(t),lambda:t+3,False)
            self.assertTrue(all(not a.position and not a.pending_side for a in accounts.values()))
            self.assertTrue(action['forecast_timely']);self.assertFalse(action['on_time'])
            self.assertEqual(sum(e['event']=='cancel_entry' for e in events),5)
    def test_staged_scientific_diff_and_provider(self):
        original=ROOT.parent/'operations_20270102_integrated'
        for n in ('capture.py','bounded_tape.py','chain.py'):
            self.assertEqual((ROOT/n).read_bytes(),(original/n).read_bytes())
        self.assertEqual((ROOT/'forecast_policies.py').read_text().replace('strict,*,forecast=True','strict').replace('not forecast or (self.name==\'S\' and not strict)','self.name==\'S\' and not strict'),(ROOT.parent/'feed_eligibility_45/policies.py').read_text())
        self.assertEqual({p.name for p in (ROOT/'candidate-host').iterdir()}-{p.name for p in (original/'candidate-host').iterdir()},{'endpoint_clock.py'})

class BatchedVisibility(unittest.TestCase):
    def test_origin_commit_exposes_the_entire_feature_suffix(self):
        t=60000;old=q(t-3400)
        allrows={x:(('B',1),old if x<=t-1500 else None,0,0) for x in range(t-3400,t+1,100)}
        calls=[]
        class Reader:
            def rows(self,a,b):
                calls.append((a,b));limit=t-2100 if len(calls)==1 else t
                return {x:v for x,v in allrows.items() if a<=x<=min(b,limit)}
        rows=auxiliary.endpoint_frames(Reader(),t,now=lambda:t+2,wait=lambda _:None)
        self.assertEqual(calls,[(t-10000,t)]*2);self.assertEqual(auxiliary.checkpoint_input(rows,t),('B',old))
