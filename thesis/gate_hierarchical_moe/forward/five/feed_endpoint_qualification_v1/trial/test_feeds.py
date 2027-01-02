"""Checks over public-format synthetic payloads. No connection is opened."""
import json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from feeds import Adapter,Invalid

def packet(uid,**change):
    return {'event':'update','channel':'spot.obu','result':{'s':'ob.BTC_USDT.50','t':10000+uid,'u':uid,**change}}
class OrderBook(unittest.TestCase):
    def setUp(self):
        self.ad=Adapter('D')
        self.seed=packet(5,full=True,b=[['100','2'],['99','2']],a=[['101','4'],['102','2']])
    def test_partial_sides_removal_and_noop(self):
        self.ad.accept(self.seed,10006)
        _,q=self.ad.accept(packet(7,U=6,b=[['100','0']]),10010)
        self.assertEqual((q['bid'],q['ask']),('99','101'))
        _,q=self.ad.accept(packet(9,U=8),10012)
        self.assertEqual((q['bid'],q['exchange_ms']),('99',10009))
    def test_no_unknown_depth(self):
        with self.assertRaisesRegex(Invalid,'before snapshot'):self.ad.accept(packet(5,U=4),10006)
        self.ad.accept(self.seed,10006)
        for msg in (packet(9,U=7),packet(6,U=6,b=[['100','0'],['99','0']]),packet(6,U=6,b=[['102','1']])):
            with self.assertRaises((Invalid,ValueError)):self.ad.accept(msg,10011)
        self.assertEqual(self.ad.last,(10005,5))
    def test_refuse_future_and_old_even_with_good_sequence(self):
        self.ad.accept(self.seed,10006)
        for received in (10005,12007):
            with self.assertRaisesRegex(Invalid,'stale'):self.ad.accept(packet(6,U=6),received)
    def test_snapshot_identity_and_duplicate(self):
        a=Adapter('B');p={'channel':'spot.order_book','event':'update','result':dict(s='BTC_USDT',l=5,t=9000,lastUpdateId=100,bids=[['100','1']],asks=[['101','1']])}
        self.assertEqual(a.accept(p,9001)[0],'accepted');self.assertEqual(a.accept(p,9002)[0],'duplicate')
        p['result'].update(t=8999,lastUpdateId=101)
        with self.assertRaisesRegex(Invalid,'backwards'):a.accept(p,9002)
if __name__=='__main__':unittest.main()
