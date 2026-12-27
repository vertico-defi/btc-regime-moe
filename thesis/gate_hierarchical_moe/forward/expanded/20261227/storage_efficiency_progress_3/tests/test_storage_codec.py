import json,sys,unittest,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from storage_codec import pack_market,unpack_market,pack_event,unpack_event
class StorageCodecTest(unittest.TestCase):
 def test_market_round_trip_preserves_nulls_decimal_text_and_large_ids(self):
  rows=[(1000,999,1001,'9999999999999999999999999','001.000000000000000001','0.000','1.2','99'),(1100,None,None,None,None,None,None,None),(1500,1000,1600,'x','1e-8','', '2.0','3')]
  self.assertEqual(unpack_market(pack_market(rows)),rows)
 def test_corruption_and_clock_rejected(self):
  with self.assertRaises(ValueError):pack_market([(200,None,None,None,None,None,None,None),(100,None,None,None,None,None,None,None)])
  with self.assertRaises(Exception):unpack_market(b'bad')
 def test_event_identity_round_trip_and_mismatch(self):
  key=json.dumps(['c','6A.G.e42'],separators=(',',':'));event={'account':key,'cohort':'c','policy':'6A.G.e42','event':'entry','t':12300,'price':1.2345678901234567};raw=json.dumps(event,sort_keys=True,separators=(',',':'),allow_nan=False).encode();self.assertEqual(unpack_event(pack_event(zlib.compress(raw),key),key),raw)
  with self.assertRaises(ValueError):pack_event(zlib.compress(raw),json.dumps(['c','different'],separators=(',',':')))

class DecisionCodecTest(unittest.TestCase):
 def test_shared_prediction_round_trip_and_exact_mismatch_fallback(self):
  from storage_codec import pack_decision,unpack_decision
  ids={'base':1,'reference':2};names={v:k for k,v in ids.items()};alias={'reference':'base'}
  for ref in ({'call':1,'p':.12345678901234567},{'call':-1,'p':.9}):
   obj={'features':{'x':-0.0},'predictions':{'base':{'call':1,'p':.12345678901234567},'reference':ref},'prepared_entry_intents':{'cohort':{'base':1,'reference':-1}}};raw=json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode();self.assertEqual(unpack_decision(pack_decision(zlib.compress(raw),ids,alias),names),raw)
 def test_alias_never_erases_numeric_representation(self):
  from storage_codec import pack_decision,pack_decision_raw,unpack_decision
  ids={'base':1,'reference':2};names={v:k for k,v in ids.items()};obj={'predictions':{'base':{'p':1,'z':0.0},'reference':{'p':1.0,'z':-0.0}},'prepared_entry_intents':{}};raw=json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode();packed=pack_decision(zlib.compress(raw),ids,{'reference':'base'});self.assertEqual(pack_decision_raw(raw,ids,{'reference':'base'}),packed);self.assertEqual(unpack_decision(packed,names),raw)

class FastDecisionCodecTest(unittest.TestCase):
 def test_fast_level_preserves_identical_structure_and_raw_bytes(self):
  from storage_codec import pack_decision_raw,unpack_decision
  from storage_codec_fast import pack_decision_raw_fast
  ids={'base':1,'reference':2};names={v:k for k,v in ids.items()};obj={'predictions':{'base':{'p':1,'z':0.0},'reference':{'p':1.0,'z':-0.0}},'prepared_entry_intents':{'c':{'base':1,'reference':0}}};raw=json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode();fast=pack_decision_raw_fast(raw,ids,{'reference':'base'});slow=pack_decision_raw(raw,ids,{'reference':'base'});self.assertEqual(zlib.decompress(fast),zlib.decompress(slow));self.assertEqual(unpack_decision(fast,names),raw)
