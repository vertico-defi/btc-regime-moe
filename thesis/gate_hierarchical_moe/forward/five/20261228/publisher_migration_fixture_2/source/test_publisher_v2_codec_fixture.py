"""Pure synthetic wire fixtures; no network, accounts, credentials or wallets."""
import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import publisher_v2_codec_fixture as c
class Tests(unittest.TestCase):
 def setUp(self):
  rows=[{'model_id':k,'upstream_seed':42,'position':0,'status':'available','equity':10000.25,'initial_equity':10000.,'realized_pnl':.25,'unrealized_pnl':0.,'cumulative_return':.000025,'max_drawdown':0.,'trades':2,'turnover':4,'last_inference_ms':100000} for k in c.ROSTER];self.s={'synthetic_fixture':True,'schema_version':2,'portfolio_count':5,'source_timestamp_ms':100000,'snapshot_timestamp_ms':100100,'last_inference_ms':100000,'portfolios':rows}
 def test_v2_roundtrip_and_nullable_values(self):
  self.s['portfolios'][0]['equity']=None;self.s['portfolios'][0]['status']='unavailable';wire=c.encode_fixture(self.s);self.assertEqual(len(wire),372);out=c.decode_versioned_fixture(wire);self.assertIsNone(out['portfolios'][0]['equity']);self.assertEqual([x['model_id'] for x in out['portfolios']],list(c.ROSTER));self.assertEqual(out['portfolios'][1]['cumulative_return'],.000025)
 def test_v1_layout_unchanged(self):
  rows=[]
  for arm in c.legacy.ARMS:
   for seed in (42,43,44):
    q=dict(self.s['portfolios'][0],model_id=f'{arm}.{seed}',seed=seed);rows.append(q)
  old={'experiment_id':'gate-moe-forward','source_timestamp_ms':100000,'snapshot_timestamp_ms':100100,'last_inference_ms':100000,'portfolios':rows};wire=c.legacy.encode(old);self.assertEqual(len(wire),1256);self.assertEqual(c.decode_versioned_fixture(wire),c.legacy.decode(wire))
 def test_nonfixture_bad_roster_and_corruption_fail(self):
  for change in ('flag','roster','nan','count','seed','negative_time','missing_equity'):
   s=copy.deepcopy(self.s)
   if change=='flag':s['synthetic_fixture']=False
   if change=='roster':s['portfolios'].reverse()
   if change=='nan':s['portfolios'][0]['equity']=float('nan')
   if change=='count':s['portfolios'][0]['trades']=-1
   if change=='seed':s['portfolios'][0]['upstream_seed']=43
   if change=='negative_time':s['last_inference_ms']=-1
   if change=='missing_equity':s['portfolios'][0]['equity']=None
   with self.assertRaises((ValueError,TypeError)):c.encode_fixture(s)
  wire=bytearray(c.encode_fixture(self.s));wire[32]=4
  with self.assertRaises(ValueError):c.decode_versioned_fixture(bytes(wire))
if __name__=='__main__':unittest.main()
