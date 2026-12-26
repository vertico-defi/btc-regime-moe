"""Synthetic chronology, expert fitting and bounded training tests."""
import hashlib,json,sys,tempfile,unittest
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import training5b as tr
class Training(unittest.TestCase):
 def test_fit_and_selection(self):
  rng=np.random.default_rng(42);data={}
  for name in tr.BLOCKS:
   S=rng.normal(size=(120,6));S[np.abs(S)<.5]=0;y=(S[:,0]+rng.normal(size=120)>.0).astype(float);data[name]={'t':np.arange(120),'S':S,'y':y}
  heads=tr.fit_experts(data);self.assertEqual(len(heads),6);self.assertTrue(all(0<=v['gain']<=2 for v in heads));a=tr.fit_allocators(data,heads);self.assertIn(a['single_expert'],range(1,7));self.assertEqual(len(a['allocators']['K4']['weights']),4);self.assertEqual(len(a['allocators']['K6']['weights']),6)
  for name in ('K4','K6'):self.assertLessEqual(a['allocators'][name]['projected_residual'],1e-9)
 def test_neutral_tie_selects_first_and_scoring_only(self):
  data={name:{'t':np.arange(6),'S':np.zeros((6,6)),'y':np.array([0.,1.,0.,1.,0.,1.])} for name in tr.BLOCKS};heads=tr.fit_experts(data);a=tr.fit_allocators(data,heads);self.assertEqual(a['single_expert'],1)
  def identity(p,y,**kwargs):
   self.assertTrue(np.all(p==.5));return {'slope':1.,'intercept':0.,'fallback':'constant'}
  c=tr.fit_calibrations(data,heads,a,identity);self.assertEqual(len(c),12);self.assertTrue(all(v['scope']=='scoring_only' for v in c.values()))
 def test_bounded_loader_and_tamper(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);(root/'features').mkdir();(root/'receipts/features').mkdir(parents=True);(root/'labels').mkdir();times=[]
   for month in range(1,13):
    t=np.array([int(datetime(2022,month,day,tzinfo=timezone.utc).timestamp()*1000) for day in (1,9,17,25,26,27)],dtype=np.int64)
    if month==12:t=np.r_[t,np.int64(tr._ms(2023,1)-60000)]
    S=np.tile(np.arange(6,dtype=float),(len(t),1));p=root/'features'/f'2022-{month:02d}.npz';np.savez(p,timestamp=t,signal_fold1=S);h=hashlib.sha256(p.read_bytes()).hexdigest();(root/'receipts/features'/f'2022-{month:02d}.json').write_text(json.dumps({'status':'verified','output_sha256':h}));times.extend(t)
   t=np.array(times,dtype=np.int64);t=t[t+tr.PURGE<tr._ms(2023,1)];obs=np.ones(len(t),bool);out=np.where(np.arange(len(t))%2,1,2).astype('i1');masks={n:(t>=lo)&(t+tr.PURGE<hi) for n,(lo,hi) in tr.bounds(1).items()};p=root/'labels/fold1.npz';np.savez(p,timestamp=t,observed=obs,outcome=out,**masks);h=hashlib.sha256(p.read_bytes()).hexdigest();(root/'receipts/training_labels_fold1.json').write_text(json.dumps({'status':'pass_pre_evaluation_label_join','fold':1,'E_outcomes_accessed':False,'output_sha256':h}));data,bind=tr.load_training(root,1,lambda:True);self.assertEqual(set(data),set(tr.BLOCKS));self.assertFalse(bind['E_outcomes_accessed']);self.assertTrue(all(np.all(v['t']<tr._ms(2023,1)) for v in data.values()));self.assertEqual(data['C']['clock_t'][-1],tr._ms(2023,1)-60000)
   with p.open('ab') as outp:outp.write(b'tamper')
   with self.assertRaisesRegex(ValueError,'unverified training labels'):tr.load_training(root,1,lambda:True)
if __name__=='__main__':unittest.main()
