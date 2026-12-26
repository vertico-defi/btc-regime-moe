"""Resume shared per-fold forecasts and adopt the identical pilot stream."""
import hashlib,json
from pathlib import Path
import scope6a
import numpy as np
import forecast6a,production6a,store6a
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design,config=production6a.configuration();fits=json.loads((ROOT/'receipts/FITS_VERIFIED.json').read_text())
 if fits.get('status')!=scope6a.status('pass_three_fold_fits') or fits.get('design_sha256')!=design:raise ValueError('all fold fits required')
 root=ROOT/'forecasts';root.mkdir(mode=0o700,parents=True,exist_ok=True);records=[]
 for fold in (1,2,3):
  if guard() is not True:raise RuntimeError('lost resource guard')
  if fold==1:
   src=ROOT/'pilot/forecasts/fold1';binding=json.loads((src/'binding.json').read_text());prior=store6a.verify_arrays(src,'phase6a_forecast','fold1',binding);pilot=json.loads((ROOT/'pilot/INTEGRATED_VERIFIED.json').read_text())
   if prior is None or binding.get('design_sha256')!=design or binding.get('fit_commit_sha256')!=sha(ROOT/'fits/fold1/COMMIT.json') or pilot.get('forecast_commit_sha256')!=sha(src/'COMMIT.json'):raise ValueError('pilot forecast not adoptable')
   target=root/'fold1'
   for name in ('binding.json','arrays.npz','COMMIT.json'):store6a.put_once(target/name,(src/name).read_bytes())
   out=store6a.verify_arrays(target,'phase6a_forecast','fold1',binding)
   if out is None or any(not np.array_equal(prior[k],out[k]) for k in prior):raise ValueError('pilot forecast adoption')
   mode='verified_pilot_adoption'
  else:out=forecast6a.generate(fold,guard,ROOT/'fits',root);mode='new_forecast'
  records.append({'fold':fold,'rows':len(out['timestamp']),'commit_sha256':sha(root/f'fold{fold}'/'COMMIT.json'),'mode':mode});print(json.dumps({'stage':'fold_forecast','fold':fold,'rows':len(out['timestamp']),'mode':mode}),flush=True)
 value={'status':scope6a.status('pass_three_shared_forecasts'),'design_sha256':design,'config_sha256':config,'folds':records,'seed_independent':True,'evaluation_outcomes_accessed':False};store6a.put_once(ROOT/'receipts/FORECASTS_VERIFIED.json',store6a.encode(value));return value
