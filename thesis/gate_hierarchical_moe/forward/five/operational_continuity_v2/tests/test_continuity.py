import sqlite3,sys,unittest
from pathlib import Path
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'source'))
from continuity import FeatureClock
from features import Clock
from account import Account
def quote(t,price=100):
    return dict(exchange_ms=t-5,receive_ms=t-2,id=t,bid=str(price-1),ask=str(price+1),mid=str(price),bid_size='10',ask_size='20')
class Continuity(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:');self.f=FeatureClock([0]*3,[1]*3,self.db,'test')
    def tearDown(self):self.db.close()
    def feed(self,t,q,epoch=0):
        self.f.frames={t:(('fixture',epoch),q,1,0)}
        return self.f.tick(t,q)
    def test_isolated_slot_and_original_clock(self):
        ref=Clock([0]*3,[1]*3);prior=None
        for t in range(60000,1860001,100):
            q=quote(t,100+(t//60000)%5)
            if t==120000:q=prior
            wanted=ref.tick(t,q)
            if t!=120000:actual=self.feed(t,q)
            prior=q
        self.assertIsNotNone(actual)
        self.assertEqual(self.f.strict,17400)
        for k in ('signals','X0','L1'):self.assertTrue((actual[k]==wanted[k]).all())
        row=self.db.execute('select t,kind,source_t,exchange_ms,receive_ms from continuity_slots').fetchone()
        self.assertEqual(row,(120000,'carried',119900,119895,119898))
    def test_one_missing_nonendpoint_without_price(self):
        ref=Clock([0]*3,[1]*3)
        for t in range(60000,1860001,100):
            q=quote(t,100+(t//60000)%5);wanted=ref.tick(t,q)
            actual=self.feed(t,None if t==120100 else q)
        self.assertIsNotNone(actual)
        self.assertEqual(self.db.execute("select t,previous_t,next_t from continuity_omissions").fetchall(),[(120100,120000,120200)])
        self.assertEqual(self.db.execute("select count(*) from continuity_slots").fetchone()[0],0)
        for k in ('signals','X0','L1'):self.assertTrue((actual[k]==wanted[k]).all())
    def test_consecutive_endpoint_or_different_connection_never_bridged(self):
        for missing,next_epoch in (({1200,1300},0),({60000},0),({1200},1)):
            self.setUp()
            start=59900 if 60000 in missing else 1000
            for t in range(start,max(missing)+201,100):
                self.feed(t,None if t in missing else quote(t),next_epoch if t>max(missing) else 0)
            self.assertFalse(self.db.execute("select 1 from continuity_omissions").fetchone())
            self.f.db.close()

    def test_stale_disconnect_and_future(self):
        self.feed(1000,quote(1000));self.f.frames={}
        self.f.tick(3000,None);self.assertEqual(self.f.origin,'missing')
        self.feed(3100,None,1);self.f.tick(3200,None);self.assertEqual(self.f.origin,'missing')
        with self.assertRaises(ValueError):self.feed(3300,quote(3500))
    def test_imputation_never_fills_or_crosses(self):
        a=Account(10000);q=quote(1000)
        self.feed(1000,q);a.step(1000,q['mid'],1)
        self.f.frames={};self.f.tick(1100,None)
        self.assertEqual(self.f.origin,'carried')
        events=a.step(1100,None);self.assertEqual(events[0]['event'],'cancel_entry');self.assertEqual(a.position,0)
        a.step(1200,'100',1);a.step(1300,'100');self.assertEqual(a.position,1)
        events=a.step(1400,None);self.assertEqual(events[0]['event'],'gap_start');self.assertEqual(a.position,1)
        self.assertFalse(any(e['event']=='exit' for e in events))
    def test_recovered_observations_only_advance_features(self):
        self.feed(1000,quote(1000))
        self.f.frames={1100:(('fixture',0),quote(1100),2,0),1200:(('fixture',0),quote(1200),3,0)}
        self.f.tick(1200,quote(1200))
        self.assertEqual(self.db.execute('select t,kind,source_t from continuity_slots').fetchall(),[(1100,'observed',1100)])
if __name__=='__main__':unittest.main()
