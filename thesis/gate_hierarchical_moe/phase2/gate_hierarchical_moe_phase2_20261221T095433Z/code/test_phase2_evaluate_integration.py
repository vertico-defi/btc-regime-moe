import json,tempfile,unittest,warnings
from pathlib import Path
from unittest.mock import patch
import numpy as np,pandas as pd
import phase2_evaluate as e
class EvaluateIntegrationTest(unittest.TestCase):
 def test_all_flat_accounts_and_undefined_sharpes(self):
  arms=e.ARMS;seeds=(42,43,44)
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);(root/'data').mkdir();(root/'review').mkdir();(root/'heads').mkdir();(root/'calibration').mkdir();(root/'review/production_complete.json').write_text(json.dumps({'status':'pass','config_sha256':'test','accounts':81}));streams={};all_times=[]
   for fold in (1,2,3):
    year=2022+fold;lo=int(pd.Timestamp(f'{year}-01-01',tz='UTC').timestamp()*1000);hi=int(pd.Timestamp(f'{year+1}-01-01',tz='UTC').timestamp()*1000);t=np.arange(lo,hi,86400000,dtype=np.int64)+60000;all_times.extend(t.tolist());n=len(t);(root/f'heads/fold{fold}.json').write_text(json.dumps({'gains':{'old_negative_Z_probe':{'gain':0},'active_J_probe':{'gain':0}}}))
    for seed in seeds:
     streams[(fold,seed)]={'timestamp':t,'B':np.full(n,.1),'group':np.zeros(n,np.int8),'I':np.zeros(n,bool),'D':np.zeros(n,bool),'N_weight':np.full(n,.5),'p_T':np.full(n,.5),'p_M':np.full(n,.5),'p_N':np.full(n,.5),'lo':lo,'hi':hi,'guard_end':hi,'cutoff':.2,'stream_sha256':'fake'};np.savez(root/f'data/fold{fold}_seed{seed}_streams.npz',**{k:v for k,v in streams[(fold,seed)].items() if isinstance(v,np.ndarray)})
     for arm in arms:(root/f'calibration/fold{fold}_seed{seed}_{arm}.json').write_text(json.dumps({'calibration':{'slope':1.}}))
   all_times=np.array(sorted(all_times),dtype=np.int64);np.savez(root/'data/development_features.npz',timestamp=all_times,I=np.zeros(len(all_times),bool),Z=np.zeros(len(all_times)),J=np.zeros(len(all_times)))
   def load(f,s,a):
    x=dict(streams[(f,s)]);x['direction']=np.full(len(x['timestamp']),.5);return x
   def account(dest,key,fingerprint,**kw):
    t=kw['t'];n=len(t);day0=kw['lo']//86400000;nd=(kw['hi']-kw['lo'])//86400000;daily=[{'day':day0+i,'return':0.,'quote_start_valid':True,'quote_end_valid':True} for i in range(nd)];r={'fold':key[0],'seed':key[1],'arm':key[2],'cell':'phase2','start':kw['lo'],'end':kw['hi'],'guard_end':kw['hi'],'complete':True,'trades':[],'events':[],'daily_returns':daily,'equity':1.,'minimum_equity':1.,'maximum_equity':1.,'maximum_drawdown':0.,'turnover':0,'cash_recovered_days':[],'group_stats':[]};tr={'timestamp':t,'B':kw['b'],'direction':kw['p'],'group':kw['groups'],'scheduled':np.ones(n,bool),'flat_opportunity':np.ones(n,bool),'order':np.zeros(n,bool),'position':np.zeros(n,np.int8),'pending':np.zeros(n,np.int8),'equity':np.ones(n)};return r,tr,{'status':'pass'}
   def labels(t,lo,hi):return np.ones(len(t),bool),np.ones(len(t),bool),np.zeros(len(t),np.int8)
   with patch.object(e,'P',root),patch.object(e,'config',return_value=({},'test')),patch.object(e,'resolver',return_value=lambda a,b:0),patch.object(e,'year_grid',return_value=None),patch.object(e,'load_stream',side_effect=load),patch.object(e,'read_phase2',side_effect=account),patch.object(e,'labels_for_purged',side_effect=labels),patch.object(e,'status',return_value=None),warnings.catch_warnings():
    warnings.simplefilter('ignore');e.evaluate()
   x=json.loads((root/'review/evaluation_checks.json').read_text());self.assertEqual(x['annual_accounts'],81);self.assertEqual(x['daily_rows'],29592);paired=pd.read_csv(root/'review/paired.csv');self.assertEqual(paired.loc[paired.contrast=='N-M','valid_draws'].sum(),0)
if __name__=='__main__':unittest.main()
