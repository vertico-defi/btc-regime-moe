import json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from inputs4a import ROOT
from feature_stage4a import sha
from store4a import verify,fingerprint
import store4a,feature_stage4a
from replay3d import TRADE
class Store(unittest.TestCase):
 def test_synthetic_account_and_corruption(self):
  spec={'design_sha256':'synthetic','forecast_sha256':'synthetic','clock_sha256':'synthetic','breakout_sha256':'synthetic','grid_month_hashes':{'synthetic':'synthetic'},'grid_source_identity':['synthetic'],'fold':1,'seed':42,'policy':'X0|F|native','cutoff':.2,'lo':0,'end':1}
  with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='synthetic-account-') as name:
   p=Path(name);data=p/'account.npz';n=3
   np.savez(data,available=np.ones(n,bool),calls=np.zeros(n,dtype='i1'),orders=np.zeros(n,bool),trades=np.zeros(0,dtype=TRADE),daily=np.zeros(365),extrema=np.array([1.,1.,1.,0.,0.]),equity=np.ones(n),position=np.zeros(n,dtype='i1'),pending=np.zeros(n,dtype='i1'),scheduled=np.ones(n,bool),midnight=np.ones(366),midnight_quote=np.ones(366,bool),entry_price=np.zeros(0),exit_price=np.zeros(0))
   (p/'COMMIT.json').write_text(json.dumps({'status':'pass','pilot':False,'fingerprint':fingerprint(spec),'sha256':sha(data)}))
   self.assertEqual(len(verify(p,spec)['daily']),365)
   with data.open('ab') as f:f.write(b'tamper')
   with self.assertRaises(ValueError):verify(p,spec)

 def test_interrupted_uncommitted_account_is_preserved_and_rebuilt(self):
  spec={'design_sha256':'synthetic','forecast_sha256':'synthetic','clock_sha256':'synthetic','breakout_sha256':'synthetic','grid_month_hashes':{'synthetic':'synthetic'},'grid_source_identity':['synthetic'],'fold':1,'seed':42,'policy':'X0|F|native','cutoff':.2,'lo':0,'end':1};n=3
  out=dict(available=np.ones(n,bool),calls=np.zeros(n,dtype='i1'),orders=np.zeros(n,bool),trades=np.zeros(0,dtype=TRADE),daily=np.zeros(365),extrema=np.array([1.,1.,1.,0.,0.]),equity=np.ones(n),position=np.zeros(n,dtype='i1'),pending=np.zeros(n,dtype='i1'),scheduled=np.ones(n,bool),midnight=np.ones(366),midnight_quote=np.ones(366,bool),entry_price=np.zeros(0),exit_price=np.zeros(0))
  with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='synthetic-recovery-') as name:
   root=Path(name);folder=root/'cells/fold1_seed42/accounts/X0_F_native';folder.mkdir(parents=True);(folder/'account.npz').write_bytes(b'interrupted')
   with patch.object(store4a,'ROOT',root),patch.object(feature_stage4a,'ROOT',root),patch.dict(os.environ,{'PHASE4A_GUARD_PID':'synthetic'}):
    self.assertEqual(len(store4a.commit(1,42,('X0','F','native'),spec,out)['daily']),365)
    preserved=list(folder.glob('account.npz.interrupted.*'));self.assertEqual(len(preserved),1);self.assertEqual(preserved[0].read_bytes(),b'interrupted')
