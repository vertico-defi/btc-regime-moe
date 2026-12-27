import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from book import Tape,parse_book

def msg(t=1000,uid=1):return {'channel':'spot.order_book','event':'update','result':{'s':'BTC_USDT','l':'5','t':t,'lastUpdateId':uid,'bids':[['99','2'],['98','1']],'asks':[['101','3'],['102','1']]}}
class Book(unittest.TestCase):
 def test_sizes_and_midpoint(self):
  q=parse_book(msg(),1000);self.assertEqual((q['bid_size'],q['ask_size'],q['mid']),('2','3','100'))
 def test_missing_size(self):
  x=msg();x['result']['bids'][0]=['99']
  with self.assertRaises(ValueError):parse_book(x,1000)
 def test_crossed_and_unsorted(self):
  x=msg();x['result']['asks'][0][0]='98'
  with self.assertRaises(ValueError):parse_book(x,1000)
  x=msg();x['result']['bids'].reverse()
  with self.assertRaises(ValueError):parse_book(x,1000)
 def test_future_and_stale(self):
  with self.assertRaises(ValueError):parse_book(msg(),999)
  with self.assertRaises(ValueError):parse_book(msg(),3001)
 def test_slot_and_duplicates(self):
  t=Tape();self.assertTrue(t.accept(msg(),1050));self.assertIsNone(t.at(1000));self.assertEqual(t.at(1100)['id'],1);self.assertFalse(t.accept(msg(),1100));self.assertIsNone(t.at(3100))
 def test_reversed_id_invalidates(self):
  t=Tape();t.accept(msg(uid=2),1000)
  with self.assertRaises(ValueError):t.accept(msg(t=1100,uid=1),1100)
  self.assertIsNone(t.at(1100))
 def test_receive_clock_reversal_invalidates(self):
  t=Tape();t.accept(msg(),1100)
  with self.assertRaises(ValueError):t.accept(msg(t=1050,uid=2),1050)
  self.assertIsNone(t.at(1100))
if __name__=='__main__':unittest.main()
