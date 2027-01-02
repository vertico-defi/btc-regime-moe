"""A native restricted scorer, durable resume, and the same frozen paper engine."""
from contextlib import closing
from pathlib import Path
import json,sqlite3,sys,time,unittest
HERE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(HERE),str(HERE/'candidate-host'),str(HERE/'tests')]
import auxiliary
from test_endpoints import q,EndpointClock
from test_admission import accounting
from common import models,ordinary

class ForecastWorker(unittest.TestCase):
    def test_isolated_worker_resume_partial_and_paper_parity(self):
        auxiliary.capacity()
        histori=[];first=None
        with closing(sqlite3.connect(':memory:')) as durable,auxiliary.worker([]) as score:
            auxiliary.ledger(durable)
            for i in range(34):
                t=(i+1)*60000;book=q(t,i);o=score('session',t,book)
                if i<30:self.assertFalse(o['E']['predictions'])
                else:
                    self.assertEqual(len(o['E']['predictions']),5)
                    self.assertEqual(o['E']['predictions'],o['F10']['predictions'])
                    self.assertEqual(o['E']['state'],o['F10']['state'])
                    if i==30:first=o['E']
                rec=dict(t=t,session='session',book=book,outputs=o);auxiliary.put(durable,rec)
            histori=auxiliary.recent(durable)
            t+=60000;old=q(t-3400,34);reference=score('session',t,old)
            self.assertFalse(reference['E']['predictions']);self.assertEqual(len(reference['F10']['predictions']),5)
            self.assertTrue(reference['F10']['beyond_execution_freshness']);self.assertFalse(reference['F10']['reset'])
        with auxiliary.worker(histori) as resumed:
            result=resumed('session',t,old)
            for n in ('E','F10'):
                self.assertEqual({k:v for k,v in result[n].items() if k!='finished_ns'},
                                 {k:v for k,v in reference[n].items() if k!='finished_ns'})
            for i in range(31):
                tt=t+(i+1)*60000;book=q(tt,i)
                if i==30:book['bid_size']=None
                out=resumed('new-session',tt,book)
                self.assertEqual(set(out['E']['predictions']),set(('VOL','NET','FIX','GATE')) if i==30 else set())
        with accounting() as (w,tick,pages,_,accounts,parent):
            model=models();engine=w.processor.engine;engine.models=model
            mean,std=model.reference.head[42][:2]
            engine.clock=EndpointClock(mean,std,w.processor.journal.db,'synthetic-clock')
            for i in range(31):
                t=(i+1)*60000;book=q(t,i)
                engine.clock.frames={t:(('recorder',0),book,0,0)}
                action,events=w.tick(t,book,lambda:t+3,False);self.assertFalse(events)
            self.assertEqual(ordinary(action['predictions']),first['predictions'])
            self.assertEqual(ordinary(action['state']),first['state'])
            self.assertTrue(action['forecast_timely']);self.assertFalse(action['risk_allowed'])
            self.assertTrue(all(a.cash==10000 and not a.pending_side and not a.position for a in accounts.values()))
