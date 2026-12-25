"""Post-lock predictive scoring of inherited X1 and new X1H policies."""
import importlib,sys
from pathlib import Path
import numpy as np
import annual_lock5a,score_stage5a,receipt5a

def _read(p):
 import json
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing scoring input')
 return json.loads(p.read_text())

def run(core,key):
 core._guard();root=core.root;design=core.design();lock=annual_lock5a.verify(root,design,core.guard);entries={x['key']:x for x in _read(root/annual_lock5a.REL)['records']};r=entries[key.name]
 pk=core.prior_key(key.fold,key.e,key.e,'X1',key.arm);E=core.parent.evaluation(pk);b_by_seed={}
 for e in (42,43,44):b_by_seed[e]=core.parent.evaluation(core.prior_key(key.fold,e,e,'X1','A'))
 p4a=core.parent.parent;p4b=root.parent/'gate_hierarchical_moe_phase4b_20261225T084552Z'
 if key.inherited and key.source=='4a':
  stem=f'fold{key.fold}_seed{key.e}';model=p4a/'models'/stem/'X1'/key.arm/'COMMIT.json';directory=p4a/'forecasts'/stem;forecast=directory/'E.npz';cal=_read(directory/'calibration.json')['records']['X1|'+key.arm];names={'weights':'w_X1_'+key.arm,'p':'p_X1_'+key.arm}
 elif key.inherited:
  model=p4b/'models'/key.name/'COMMIT.json';directory=p4b/'forecasts'/key.name;forecast=directory/'forecast.npz';cal=_read(directory/'calibration.json');names={'weights':'weights','p':'p'}
 else:
  model=root/'models'/key.name/'COMMIT.json';directory=root/'forecasts'/key.name;forecast=directory/'forecast.npz';cal=_read(directory/'calibration.json');names={'weights':'weights','p':'p'}
 with np.load(forecast,allow_pickle=False) as z:prediction={'timestamp':z['timestamp'].copy(),'B':z['B'].copy(),'weights':z[names['weights']].copy(),'p':z[names['p']].copy()}
 meta=_read(model);best=int(meta['best_epoch']);bindings={'forecast_commit_sha256':r['forecast_commit_sha256'],'account_commit_sha256':r['account_commit_sha256'],'model_commit_sha256':receipt5a.sha(model),'annual_lock_sha256':lock['sha256']}
 scorer_path=core.parent.src/'forecast_scoring4a.py'
 if receipt5a.sha(scorer_path)!=core.parent.manifest['src/forecast_scoring4a.py']:raise ValueError('parent scorer changed')
 sys.path.insert(0,str(core.parent.src))
 try:
  scorer=importlib.import_module('forecast_scoring4a')
  if Path(scorer.__file__).resolve()!=scorer_path:raise ValueError('incorrect scoring module')
 finally:sys.path.remove(str(core.parent.src))
 parent_key=key.name.replace('_X1H_','_X1_');parent_score=p4b/'scores'/parent_key/'score.json';stage=p4b/'receipts/stages/score'/(parent_key+'.json');science=_read(p4b/'SCIENCE_COMPLETE.json')
 if receipt5a.sha(stage)!=science['files']['receipts/stages/score/'+parent_key+'.json']:raise ValueError('parent score-stage commitment changed')
 item=_read(stage)['artifacts']['scores/'+parent_key+'/score.json']
 if receipt5a.sha(parent_score)!=item['sha256']:raise ValueError('parent score bytes changed')
 previous=_read(parent_score)
 if previous.get('status')!='pass_post_account_scoring' or previous.get('key')!=parent_key:raise ValueError('parent E-label provenance missing')
 def labels_reader(*args):
  core.parent._label_unchanged();result=core.parent.labels(*args);core.parent._label_unchanged()
  if result.get('prefix_sha256')!=previous.get('label_prefix_sha256') or result.get('prefix_bytes')!=previous.get('label_prefix_bytes'):raise ValueError('bounded E-label prefix differs from authenticated predecessor')
  return result
 return score_stage5a.run(root,key,E,prediction,slope=float(cal['slope']),b_by_seed=b_by_seed,best_epoch=best,design_sha256=design,bindings=bindings,labels_reader=labels_reader,scorer=scorer.score,guard=core.guard)
