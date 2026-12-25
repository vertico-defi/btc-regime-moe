import unittest
from training4a import design
from inputs4a import ROOT
class TrainingGuard(unittest.TestCase):
 def test_no_training_without_design_freeze(self):
  if (ROOT/'DESIGN_FROZEN.json').exists():self.skipTest('only applicable before design freeze')
  with self.assertRaises(RuntimeError):design()
 def test_synthetic_cell_registry(self):
  import os
  import numpy as np
  from unittest.mock import patch
  import training4a as m
  from model_inputs4a import training_scalers,inputs
  from mixture4a import expert,gate
  rng=np.random.default_rng(42);n=40
  x=rng.normal(size=(n,9));h=rng.normal(size=(n,5));u=rng.normal(size=(n,8));l=rng.normal(size=(n,8));y=np.arange(n)%2
  masks={'A_fit':np.arange(n)<12,'A_validation':(np.arange(n)>=12)&(np.arange(n)<20),'B_fit':(np.arange(n)>=20)&(np.arange(n)<32),'B_validation':np.arange(n)>=32}
  sc=training_scalers(x,u,l,masks['A_fit']);views=inputs(x,h,u,l,sc);out={'t':np.arange(n,dtype='i8'),'y':y.astype(float)};calls=[]
  def fake_fit(fold,seed,kind,condition,*args):
   calls.append((kind,condition));return gate(fold,seed,kind,condition) if kind in ('A','N') else expert(fold,seed,kind,condition)
  def stream(fold,seed,bank,condition,nets,out,masks,views,*args):
   X=views[condition][0];return ({'z_'+k:m.logits(nets,X[masks[k]]) for k in ('B_fit','B_validation')},{'fixture':'only'})
  with patch.dict(os.environ,{'PHASE4A_GUARD_PID':'synthetic'}),patch.object(m,'design',return_value=({},'synthetic')),patch.object(m,'fold_inputs',return_value=(out,masks,sc,views)),patch.object(m,'save_scalers',return_value='synthetic'),patch.object(m,'do_fit',side_effect=fake_fit),patch.object(m,'seal_training_stream',side_effect=stream),patch.object(m,'bank_commits',return_value={'fixture':'only'}):
   banks,gates=m.fit_cell(1,42)
  self.assertEqual(len(calls),20);self.assertEqual(set(banks),{'B0','B1','B3'});self.assertEqual(len(gates),8)
  self.assertFalse(any(kind.startswith('E') and cond=='X2' for kind,cond in calls))

 def test_selected_bank_stream_is_keyed_immutable_and_reusable(self):
  import json,tempfile
  from pathlib import Path
  from unittest.mock import patch
  import numpy as np
  import training4a as m
  import feature_stage4a as fs
  from mixture4a import expert
  rng=np.random.default_rng(411);n=18;X=rng.normal(size=(n,17));t=np.arange(n,dtype='i8')*60000
  masks={'B_fit':np.arange(n)<6,'B_validation':(np.arange(n)>=6)&(np.arange(n)<12),'C':np.arange(n)>=12};nets=[expert(1,42,'E'+str(i),'X1') for i in range(1,5)]
  with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='synthetic-bank-stream-') as name:
   root=Path(name)
   with patch.object(m,'ROOT',root),patch.object(fs,'ROOT',root):
    for i,net in enumerate(nets,1):
     folder=root/f'models/fold1_seed42/X1/E{i}';digest=m.selected(folder,net)
     (folder/'COMMIT.json').write_text(json.dumps({'status':'selected','selected_sha256':digest}))
    args=(1,42,'B1','X1',nets,{'t':t},masks,{'X1':(X,None)},'synthetic-design','synthetic-scaler')
    values,refs=m.seal_training_stream(*args);again,again_refs=m.seal_training_stream(*args)
    self.assertEqual(refs,again_refs);np.testing.assert_array_equal(values['z_B_fit'],again['z_B_fit'])
    np.testing.assert_array_equal(values['t_C'],t[masks['C']]);self.assertEqual(values['p_C'].shape,(6,4))
    with (root/'models/fold1_seed42/streams/B1/BC.npz').open('ab') as f:f.write(b'tamper')
    with self.assertRaises(ValueError):m.seal_training_stream(*args)
