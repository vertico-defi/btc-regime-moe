"""Synthetic failed-stage recovery across a real process restart."""
import copy,hashlib,subprocess,sys,unittest,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import publisher_v2_codec_fixture as codec
from publisher_staging_store_fixture import SyntheticStore,ROOT
from publisher_migration_fixture import FixtureConsumer
class Tests(unittest.TestCase):
 def snapshot(self,t):
  rows=[{'model_id':k,'upstream_seed':42,'position':0,'status':'available','equity':10000.,'initial_equity':10000.,'realized_pnl':0.,'unrealized_pnl':0.,'cumulative_return':0.,'max_drawdown':0.,'trades':0,'turnover':0,'last_inference_ms':t} for k in codec.ROSTER]
  return {'synthetic_fixture':True,'schema_version':2,'portfolio_count':5,'source_timestamp_ms':t,'snapshot_timestamp_ms':t+10,'last_inference_ms':t,'portfolios':rows}
 def run_recovery(self,reason):
  folder=ROOT/'tmp/synthetic'/('publisher_recovery_'+uuid.uuid4().hex);auth=b'a'*32;old=codec.encode_fixture(self.snapshot(100000));new=codec.encode_fixture(self.snapshot(100100));bad=new if reason=='digest_mismatch' else old
  store=SyntheticStore(folder,auth)
  try:
   store.call('begin',auth,1,hashlib.sha256(old).digest());store.call('append',auth,1,0,old);store.call('commit',auth,1)
   store.call('begin',auth,2,b'x'*32 if reason=='digest_mismatch' else hashlib.sha256(bad).digest());store.call('append',auth,2,0,bad)
   with self.assertRaises(ValueError):store.call('commit',auth,2)
   self.assertEqual(store.state.staged['rejection'],reason);self.assertEqual(store.state.committed,old)
   with self.assertRaises(BlockingIOError):SyntheticStore(folder,auth)
  finally:store.close()
  code="""import hashlib,sys
sys.path.insert(0,sys.argv[1])
from publisher_staging_store_fixture import SyntheticStore
s=SyntheticStore(sys.argv[2],b'a'*32)
try:
 assert s.state.staged['rejection']==sys.argv[3] and s.state.committed==bytes.fromhex(sys.argv[4])
 try:s.call('abort_failed',b'b'*32,2);raise AssertionError('unauthorized abort')
 except ValueError:pass
 s.call('abort_failed',b'a'*32,2)
 b=bytes.fromhex(sys.argv[5]);s.call('begin',b'a'*32,2,hashlib.sha256(b).digest());s.call('append',b'a'*32,2,0,b);s.call('commit',b'a'*32,2)
finally:s.close()
"""
  p=subprocess.run([sys.executable,'-I','-B','-c',code,str(HERE),str(folder),reason,old.hex(),new.hex()],capture_output=True,text=True,timeout=20);self.assertEqual(p.returncode,0,p.stderr)
  store=SyntheticStore(folder,auth)
  try:
   self.assertEqual(store.state.committed,new);self.assertEqual(store.state.sequence,2);self.assertIsNone(store.state.staged);self.assertEqual(len(store.state.rejections),1);self.assertEqual(store.state.rejections[0]['reason'],reason);self.assertEqual(store.state.rejections[0]['payload_hex'],bad.hex());self.assertEqual(FixtureConsumer().ingest(store.state.committed,synthetic_fixture=True)['count'],5)
  finally:store.close()
 def test_digest_rejection_recovery(self):self.run_recovery('digest_mismatch')
 def test_timestamp_rejection_recovery(self):self.run_recovery('nonmonotone_source')
if __name__=='__main__':unittest.main()
