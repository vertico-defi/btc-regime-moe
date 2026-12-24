import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import evaluation4a as ev
from feature_stage4a import sha
from inputs4a import ROOT
from inference4a import KEYS
from replay3d import TRADE
from store4a import fingerprint
class EvaluationFixture(unittest.TestCase):
 def test_cell_hashes_and_account_reconciliation(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='synthetic-eval-') as name:
   root=Path(name);cell=root/'cells/fold1_seed42';refs={};returns=[];ext=[]
   for key in KEYS:
    path=cell/'accounts'/'_'.join(key);path.mkdir(parents=True);spec={'design_sha256':'synthetic','forecast_sha256':'synthetic','clock_sha256':'synthetic','breakout_sha256':'synthetic','grid_month_hashes':{'synthetic':'synthetic'},'grid_source_identity':['synthetic'],'fold':1,'seed':42,'policy':'|'.join(key),'cutoff':.2,'lo':0,'end':1};n=2
    np.savez(path/'account.npz',available=np.ones(n,bool),calls=np.zeros(n,dtype='i1'),orders=np.zeros(n,bool),trades=np.zeros(0,dtype=TRADE),daily=np.zeros(365),extrema=np.array([1.,1.,1.,0.,0.]),equity=np.ones(n),position=np.zeros(n,dtype='i1'),pending=np.zeros(n,dtype='i1'),scheduled=np.ones(n,bool),midnight=np.ones(366),midnight_quote=np.ones(366,bool),entry_price=np.zeros(0),exit_price=np.zeros(0))
    m={'status':'pass','pilot':False,'fingerprint':fingerprint(spec),'sha256':sha(path/'account.npz'),'spec':spec};(path/'COMMIT.json').write_text(json.dumps(m));refs['|'.join(key)]=sha(path/'COMMIT.json');returns.append(np.zeros(365));ext.append(np.array([1.,1.,1.,0.,0.]))
   data=cell/'economics.npz';np.savez(data,returns=np.stack(returns),extrema=np.stack(ext),valid=np.ones((22,365),bool),keys=np.array(['|'.join(k) for k in KEYS]))
   (cell/'COMMIT.json').write_text(json.dumps({'status':'pass','pilot':False,'fold':1,'seed':42,'design_sha256':'synthetic','economics_sha256':sha(data),'accounts':refs}))
   with patch.object(ev,'ROOT',root),patch.object(ev,'verify_cell_inputs',return_value={'forecast_sha256':'synthetic','clock_sha256':'synthetic','breakout_sha256':'synthetic','grid_month_hashes':{'synthetic':'synthetic'},'grid_source_identity':['synthetic'],'native':.2,'lo':0,'end':1}):
    r,e=ev._cell(1,42,'synthetic');self.assertEqual(r.shape,(22,365));self.assertEqual(e.shape,(22,5))
    with data.open('ab') as f:f.write(b'tamper')
    with self.assertRaises(ValueError):ev._cell(1,42,'synthetic')
