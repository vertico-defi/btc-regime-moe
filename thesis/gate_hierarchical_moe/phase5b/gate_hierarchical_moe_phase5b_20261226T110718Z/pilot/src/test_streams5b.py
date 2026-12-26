import datetime,hashlib,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import streams5b

def ms(y,m):return int(datetime.datetime(y,m,1,tzinfo=datetime.timezone.utc).timestamp()*1000)
class StreamClock(unittest.TestCase):
 def test_full_clock_and_upstream_breakout_parity(self):
  t=np.array([1,2],dtype=np.int64);S=np.zeros((2,6));b=np.array([0.,.2]);heads=[{'expert':i,'scale':1.,'gain':0.} for i in range(1,7)];alloc={'single_expert':1,'allocators':{'K4':{'weights':np.full(4,.25)},'K6':{'weights':np.full(6,1/6)}}}
  out=streams5b.evaluation_forecast(t,S,t.copy(),b,heads,alloc);self.assertEqual(out['policies'].shape,(2,12));self.assertTrue(np.all(out['policies']==.5));self.assertTrue(np.array_equal(out['breakout'],b))
  with self.assertRaisesRegex(ValueError,'clock/probability'):streams5b.evaluation_forecast(t,S,t+1,b,heads,alloc)
 def test_sealed_bc_forecasts_and_hit_join(self):
  data={name:{'clock_t':np.array([1,2,3],dtype=np.int64),'clock_S':np.array([[0.]*6,[1.]*6,[-1.]*6])} for name in ('B_fit','B_validation','C')}
  heads=[{'expert':i,'scale':1.,'gain':1.} for i in range(1,7)]
  streams=streams5b.training_forecasts(data,heads)
  self.assertTrue(np.array_equal(streams['B_fit_experts'][0],np.full(6,.5)))
  self.assertTrue(np.array_equal(streams5b.select_hits(streams,'B_fit',np.array([1,3],dtype=np.int64)),streams['B_fit_experts'][[0,2]]))
  with self.assertRaisesRegex(ValueError,'outside sealed'):streams5b.select_hits(streams,'C',np.array([4],dtype=np.int64))
 def test_month_membership_even_for_hash_valid_artifact(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);(root/'features').mkdir();(root/'receipts/features').mkdir(parents=True)
   for m in range(1,13):
    n=f'2023-{m:02d}';p=root/'features'/f'{n}.npz';np.savez(p,timestamp=np.array([ms(2023,m)],dtype=np.int64),signal_fold1=np.zeros((1,6)))
    (root/'receipts/features'/f'{n}.json').write_text(json.dumps({'status':'verified','output_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}))
   ts,_,_=streams5b.evaluation_signals(root,1,lambda:True);self.assertEqual(len(ts),12)
   p=root/'features/2023-02.npz';np.savez(p,timestamp=np.array([ms(2023,1)+1000],dtype=np.int64),signal_fold1=np.zeros((1,6)))
   (root/'receipts/features/2023-02.json').write_text(json.dumps({'status':'verified','output_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}))
   with self.assertRaisesRegex(ValueError,'invalid evaluation signal input'):streams5b.evaluation_signals(root,1,lambda:True)
if __name__=='__main__':unittest.main()
