"""Synthetic feature -> fit -> forecast -> account integration, never production evidence."""
import json,os,tempfile,unittest
from datetime import datetime,timezone
from pathlib import Path
from unittest.mock import patch
import numpy as np
import torch
from inputs4a import ROOT
from fit_core4a import fit
from mixture4a import expert,gate
from model_inputs4a import inputs,training_scalers
from forecasts4a import routed
from training4a import logits,selected,restore
from replay4a import account
from replay3d import DAY
import store4a,feature_stage4a
import evaluation4a
import training4a,fit_core4a
import forecast_stage4a
import replay_stage4a,grid4a
from inference4a import KEYS,infer

class ConnectedFixture(unittest.TestCase):
 def test_production_fit_cell_persists_and_resumes_synthetic_inputs(self):
  rng=np.random.default_rng(4110);n=64
  x=rng.normal(size=(n,9));h=rng.normal(size=(n,5));u=rng.normal(size=(n,8));l=rng.normal(size=(n,8));y=(np.arange(n)%2).astype(float);t=np.arange(n,dtype='i8')*60000
  idx=np.arange(n);masks={'A_fit':idx<16,'A_validation':(idx>=16)&(idx<24),'B_fit':(idx>=24)&(idx<40),'B_validation':(idx>=40)&(idx<48),'C':idx>=48}
  sc=training_scalers(x,u,l,masks['A_fit']);views=inputs(x,h,u,l,sc);fixture={'t':t,'y':y}
  with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='synthetic-cell-driver-') as name:
   root=Path(name);actual_fit=training4a.fit
   def fast_fit(*args,**kwargs):return actual_fit(*args,max_epochs=2,**kwargs)
   with patch.object(training4a,'ROOT',root),patch.object(fit_core4a,'ROOT',root),patch.object(feature_stage4a,'ROOT',root),patch.object(training4a,'design',return_value=({},'synthetic-only')),patch.object(training4a,'fold_inputs',return_value=(fixture,masks,sc,views)),patch.object(training4a,'fit',side_effect=fast_fit),patch.dict(os.environ,{'PHASE4A_GUARD_PID':'synthetic-only'}):
    banks,gates=training4a.fit_cell(1,42)
    self.assertEqual(sum(len(list((root/f'models/fold1_seed42/{condition}').glob('*/COMMIT.json'))) for condition in ('X0','X1','X2','X3')),20)
    self.assertEqual(len(list((root/'models').glob('fold1_seed42/streams/*/COMMIT.json'))),3)
    with patch.object(training4a,'fit',side_effect=AssertionError('verified fits must be reused')):
     restored_banks,restored_gates=training4a.fit_cell(1,42)
    for bank in banks:
     for left,right in zip(banks[bank],restored_banks[bank]):
      for key,value in left.state_dict().items():self.assertTrue(torch.equal(value,right.state_dict()[key]))
    self.assertEqual(set(gates),set(restored_gates))
    # Twelve tiny fixture months exercise the real forecast stage's key joins,
    # calibration, checkpoint bindings and restart behavior without market data.
    fake_ex=root/'synthetic_upstream';upstream=fake_ex/'gate_hierarchical_moe_phase3a_20261221T222741Z';(upstream/'data').mkdir(parents=True)
    frozen={'feature_months':{}};times=[];contexts=[]
    for month in range(1,13):
     start=int(datetime(2023,month,1,tzinfo=timezone.utc).timestamp()*1000);tt=np.array([start,start+60000],dtype='i8');xx=rng.normal(size=(2,9));hh=rng.normal(size=(2,5));uu=rng.normal(size=(2,8));ll=rng.normal(size=(2,8));label=f'2023-{month:02}'
     folder=root/'features';folder.mkdir(exist_ok=True);path=folder/f'{label}.npz';np.savez(path,selected_timestamp=tt,X_fold1=xx,h_fold1=hh,U=uu,L=ll);digest=feature_stage4a.sha(path);(folder/f'{label}.json').write_text(json.dumps({'sha256':digest}));frozen['feature_months'][label]=digest;times.append(tt);contexts.append(hh)
    source=upstream/'data/fold1_seed42_E.npz';np.savez(source,timestamp=np.concatenate(times),h=np.concatenate(contexts),B=np.full(24,.8))
    cfg=upstream/'CONFIG_FROZEN.json';cfg.write_text(json.dumps({'artifact_sha256':{'data/fold1_seed42_E.npz':feature_stage4a.sha(source)}}));real_sha=forecast_stage4a.sha
    def fixture_sha(path):
     return 'c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8' if Path(path)==cfg else real_sha(path)
    with patch.object(forecast_stage4a,'ROOT',root),patch.object(forecast_stage4a,'EX',fake_ex),patch.object(forecast_stage4a,'design',return_value=(frozen,'synthetic-only')),patch.object(forecast_stage4a,'fold_inputs',return_value=(fixture,masks,sc,views)),patch.object(forecast_stage4a,'sha',side_effect=fixture_sha):
     partial=root/'forecasts/fold1_seed42';partial.mkdir(parents=True);(partial/'E.tmp.npz').write_bytes(b'interrupted synthetic forecast')
     result=forecast_stage4a.run(1,42,banks,gates);self.assertEqual(result['rows'],24);self.assertFalse(result['E_labels_accessed'])
     preserved=list(partial.glob('E.tmp.npz.interrupted.*'));self.assertEqual(len(preserved),1);self.assertEqual(preserved[0].read_bytes(),b'interrupted synthetic forecast')
     with np.load(root/'forecasts/fold1_seed42/E.npz',allow_pickle=False) as z:
      self.assertEqual(z['z_B1'].shape,(24,4));self.assertEqual(z['P_B1'].shape,(24,4));self.assertNotIn('p_X2_F',z.files)
     with patch.object(forecast_stage4a,'fold_inputs',side_effect=AssertionError('verified forecasts must be reused')):
      self.assertEqual(forecast_stage4a.run(1,42,restored_banks,restored_gates),result)
    pilot=root/'pilot/INTEGRATED_VERIFIED.json';pilot.parent.mkdir();pilot.write_text(json.dumps({'status':'pass','scope':'synthetic-only'}))
    (root/'CONFIG_FROZEN.json').write_text(json.dumps({'design_sha256':'synthetic-only','pilot_sha256':feature_stage4a.sha(pilot),'scope':'synthetic-only'}))
    class SyntheticGrid:
     def __init__(self):self.months={f'2023-{month:02}':{'sha256':f'synthetic-{month:02}'} for month in range(1,13)}
     def _identity(self):return (1,2,3,4,5)
     def read(self,lo,end):return np.broadcast_to(np.array([100.]),((end-lo)//100,))
    class SyntheticDecimal:
     def direction(self,*args):raise AssertionError('flat synthetic prices never touch a barrier')
    with patch.object(replay_stage4a,'ROOT',root),patch.object(replay_stage4a,'design',return_value=(frozen,'synthetic-only')),patch.object(replay_stage4a,'Grid',SyntheticGrid),patch.object(grid4a,'Grid',SyntheticGrid),patch.object(replay_stage4a,'DecimalMidpoint',SyntheticDecimal),patch.object(replay_stage4a,'cutoff',return_value=.2),patch.object(replay_stage4a,'prior_control',return_value=None),patch.object(store4a,'ROOT',root),patch.object(evaluation4a,'ROOT',root):
     commit=replay_stage4a.commit;counter=[]
     def interrupt_after_third(*args,**kwargs):
      value=commit(*args,**kwargs);counter.append(args[2])
      if len(counter)==3:raise InterruptedError('synthetic replay interruption')
      return value
     with patch.object(replay_stage4a,'commit',side_effect=interrupt_after_third):
      with self.assertRaises(InterruptedError):replay_stage4a.run_cell(1,42)
     before={key:feature_stage4a.sha(store4a._safe(1,42,key)/'COMMIT.json') for key in counter};self.assertEqual(len(before),3)
     cell=replay_stage4a.run_cell(1,42);self.assertEqual(cell['status'],'pass');self.assertEqual(len(cell['accounts']),22)
     self.assertEqual(before,{key:feature_stage4a.sha(store4a._safe(1,42,key)/'COMMIT.json') for key in counter})
     with patch.object(SyntheticGrid,'read',side_effect=AssertionError('verified replays must be reused')):
      self.assertEqual(replay_stage4a.run_cell(1,42),cell)
     returns,extrema=evaluation4a._cell(1,42,'synthetic-only');self.assertEqual(returns.shape,(22,365));self.assertEqual(extrema.shape,(22,5))
     # Exercise paired inference on the actual replay-derived synthetic returns;
     # the extra idle day models the leap-year boundary in this fixture only.
     days=np.concatenate((returns.T,np.vstack((returns.T,np.zeros((1,22)))),returns.T),axis=0);daily=np.repeat(days[:,None,:],3,axis=1)
     intervals=infer(daily,draws=100,batch=10);self.assertEqual(len(intervals),132)
     self.assertTrue(all(row['valid']+row['undefined']==100 for row in intervals))

 def test_fitted_shared_bank_forecasts_and_account(self):
  rng=np.random.default_rng(411);n=24
  x=rng.normal(size=(n,9));h=rng.normal(size=(n,5));u=rng.normal(size=(n,8));l=rng.normal(size=(n,8));y=(x[:,0]>0).astype(float)
  train=np.arange(n)<16;valid=~train
  views=inputs(x,h,u,l,training_scalers(x,u,l,train))
  self.assertIs(views['X1'][0],views['X2'][0])
  with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='synthetic-connected-') as name:
   root=Path(name);banks={}
   for bank,condition in (('B0','X0'),('B1','X1'),('B3','X3')):
    data=views[condition][0];models=[]
    for i in range(1,5):
     net,_=fit(1,42,'E'+str(i),(data[train],y[train]),(data[valid],y[valid]),condition=condition,fingerprint='synthetic',checkpoint_dir=root/bank/str(i),max_epochs=2,patience=20,batch_size=8)
     destination=root/'selected'/bank/str(i);digest=selected(destination,net);(destination/'COMMIT.json').write_text(json.dumps({'fingerprint':'synthetic','selected_sha256':digest}))
     restored=restore(destination,expert(1,42,'E'+str(i),condition),'synthetic')
     for key,value in net.state_dict().items():self.assertTrue(torch.equal(value,restored.state_dict()[key]))
     models.append(restored)
    banks[bank]=models
   gates={}
   for condition,bank in (('X0','B0'),('X1','B1'),('X2','B1'),('X3','B3')):
    X,H=views[condition];z=logits(banks[bank],X)
    for kind in ('A','N'):
     gates[(condition,kind)],_=fit(1,42,kind,(H[train],y[train],z[train]),(H[valid],y[valid],z[valid]),condition=condition,fingerprint='synthetic',checkpoint_dir=root/condition/kind,max_epochs=2,patience=20,batch_size=8)
   forecasts=routed(views,banks,gates,np.full(n,.8))
   self.assertIs(forecasts['X1','F'],forecasts['X2','F'])
   np.testing.assert_array_equal(forecasts['X1','F']['p'],forecasts['X2','F']['p'])
   t=np.arange(n,dtype='i8')*60000;grid=np.full(864000,100.)
   outputs=[]
   for condition in ('X1','X2'):
    result=account(t,np.full(n,.8),forecasts[condition,'F']['p'],np.ones(n,bool),.2,'p20',0,DAY,grid,None,'F')
    outputs.append(result)
   for key in ('calls','orders','daily','extrema','trades'):
    np.testing.assert_array_equal(outputs[0][key],outputs[1][key])
   # The synthetic market has no more decisions after its first day and stays
   # flat for the other 364 days. This is a fixture, not an annual replay.
   a=outputs[0];self.assertEqual(len(a['daily']),1);self.assertAlmostEqual(a['midnight'][-1],a['terminal'])
   a['daily']=np.r_[a['daily'],np.zeros(364)];a['midnight']=np.r_[a['midnight'],np.full(364,a['terminal'])];a['midnight_quote']=np.r_[a['midnight_quote'],np.ones(364,dtype=bool)]
   spec={'design_sha256':'synthetic-only','forecast_sha256':'synthetic-only','clock_sha256':'synthetic-only','breakout_sha256':'synthetic-only','grid_month_hashes':{'synthetic':'synthetic'},'grid_source_identity':['synthetic-only'],'fold':1,'seed':42,'policy':'X1|F|p20','cutoff':.2,'lo':0,'end':365*DAY}
   with patch.object(store4a,'ROOT',root),patch.object(feature_stage4a,'ROOT',root),patch.dict(os.environ,{'PHASE4A_GUARD_PID':'synthetic-only'}):
    stored=store4a.commit(1,42,('X1','F','p20'),spec,a);recovered=store4a.commit(1,42,('X1','F','p20'),spec,a)
    np.testing.assert_array_equal(stored['daily'],recovered['daily']);np.testing.assert_array_equal(stored['trades'],a['trades'])
    specs={('X1','F','p20'):spec}
    for key in KEYS:
     if key in specs:continue
     condition,arm,screen=key
     result=account(t,np.full(n,.8),forecasts[condition,arm]['p'],np.ones(n,bool),.2,screen,0,DAY,grid,None,arm)
     self.assertAlmostEqual(result['midnight'][-1],result['terminal'])
     result['daily']=np.r_[result['daily'],np.zeros(364)];result['midnight']=np.r_[result['midnight'],np.full(364,result['terminal'])];result['midnight_quote']=np.r_[result['midnight_quote'],np.ones(364,dtype=bool)]
     item={**spec,'policy':'|'.join(key)};specs[key]=item;store4a.commit(1,42,key,item,result)
    store4a.commit_cell(1,42,specs,'synthetic-only')
    external={k:spec[k] for k in ('forecast_sha256','clock_sha256','breakout_sha256','grid_month_hashes','grid_source_identity','lo','end')};external['native']=.2
    with patch.object(evaluation4a,'ROOT',root),patch.object(evaluation4a,'verify_cell_inputs',return_value=external):
     returns,extrema=evaluation4a._cell(1,42,'synthetic-only')
     self.assertEqual(returns.shape,(22,365));self.assertEqual(extrema.shape,(22,5))
    target=root/'cells/fold1_seed42/accounts/X1_F_p20/account.npz'
    with target.open('ab') as f:f.write(b'tamper')
    with self.assertRaises(ValueError):store4a.commit(1,42,('X1','F','p20'),spec,a)
