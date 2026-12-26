"""Resume fold fits and adopt identical, verified fold-one pilot artifacts."""
import hashlib,json
from pathlib import Path
import scope6a
import design6a,production6a,store6a,training6a
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design,config=production6a.configuration();root=ROOT/'fits';root.mkdir(mode=0o700,parents=True,exist_ok=True);records=[]
 for fold in (1,2,3):
  if guard() is not True:raise RuntimeError('lost resource guard')
  if fold==1:
   *_,base=training6a.inputs(1,guard);source=ROOT/'pilot/fits/fold1';binding,_,_,_=training6a.fit_binding(1,base,source);out=store6a.verify(source,'phase6a_fit','fold1',binding);pilot=json.loads((ROOT/'pilot/INTEGRATED_VERIFIED.json').read_text())
   if out is None or pilot.get('fit_commit_sha256')!=sha(source/'COMMIT.json'):raise ValueError('pilot fit not adoptable')
   target=root/'fold1'
   for name in ('gains/binding.json','gains/payload.json','gains/COMMIT.json','C_forecast/binding.json','C_forecast/arrays.npz','C_forecast/COMMIT.json','binding.json','payload.json','COMMIT.json'):store6a.put_once(target/name,(source/name).read_bytes())
   if store6a.verify(target,'phase6a_fit','fold1',binding)!=out or sha(target/'COMMIT.json')!=sha(source/'COMMIT.json'):raise ValueError('pilot fit adoption')
   mode='verified_pilot_adoption'
  else:training6a.fit(fold,guard,root);mode='new_fit'
  records.append({'fold':fold,'commit_sha256':sha(root/f'fold{fold}'/'COMMIT.json'),'mode':mode});print(json.dumps({'stage':'fold_fit','fold':fold,'mode':mode}),flush=True)
 value={'status':scope6a.status('pass_three_fold_fits'),'design_sha256':design,'config_sha256':config,'folds':records,'fit_once_per_fold':True};store6a.put_once(ROOT/'receipts/FITS_VERIFIED.json',store6a.encode(value));return value
