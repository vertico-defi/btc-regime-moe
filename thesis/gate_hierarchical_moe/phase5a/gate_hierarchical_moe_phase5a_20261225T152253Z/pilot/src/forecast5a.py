"""Frozen X1H forecasts and scoring-only C calibration; no E outcomes."""
import json,os,tempfile,uuid
from pathlib import Path
import numpy as np
import gate_bridge5a as gate
import hmmfit5a

def run(root,key,training,evaluation,calibrate,bindings,design_sha,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('forecast requires guarded worker')
 if key.inherited or key.condition!='X1H':raise ValueError('only new X1H forecasts are generated')
 if hmmfit5a.sha(root/'DESIGN_FROZEN.json')!=design_sha:raise ValueError('design changed')
 gatefolder=root/'models'/key.name;model=gatefolder/'COMMIT.json';meta=json.loads(model.read_text())
 if model.is_symlink() or meta.get('status')!='selected' or meta.get('key')!=key.name or meta.get('design_sha256')!=design_sha or meta.get('selected_sha256')!=hmmfit5a.sha(gatefolder/'selected.npz'):raise ValueError('selected gate provenance')
 with np.load(gatefolder/'selected.npz',allow_pickle=False) as x:weights={n:x[n].copy() for n in x.files}
 folder=root/'forecasts'/key.name;folder.mkdir(parents=True,mode=0o700,exist_ok=True);target=folder/'forecast.npz';cal=folder/'calibration.json';marker=folder/'COMMIT.json'
 spec={'key':key.name,'design_sha256':design_sha,'model_commit_sha256':hmmfit5a.sha(model),'bindings':bindings}
 if marker.exists():
  if marker.is_symlink():raise ValueError('unsafe forecast marker')
  m=json.loads(marker.read_text())
  if m.get('spec')!=spec or m.get('forecast_sha256')!=hmmfit5a.sha(target) or m.get('calibration_sha256')!=hmmfit5a.sha(cal) or m.get('E_labels_accessed') is not False:raise ValueError('forecast provenance changed')
  return m
 net=gate.restore_gate(key,weights);c=training['C'];score=gate.calibrate_c(key,net,c.H,c.P,c.y,calibrate);pred=gate.predict_e(key,net,evaluation.H,evaluation.P,evaluation.b)
 if guard() is not True:raise RuntimeError('guard lost')
 for p in (target,cal):
  if p.is_symlink():raise ValueError('unsafe forecast output')
  if p.exists():os.rename(p,p.with_name(p.name+'.interrupted.'+uuid.uuid4().hex))
 fd,tmp=tempfile.mkstemp(dir=folder,prefix='.forecast-',suffix='.npz')
 try:
  with os.fdopen(fd,'wb') as f:np.savez_compressed(f,timestamp=evaluation.t,B=pred['B'],weights=pred['weights'],p=pred['p'],joint=pred['joint'],C_timestamp=c.t,C_p=score['p'],C_y=c.y);f.flush();os.fsync(f.fileno())
  os.link(tmp,target)
 finally:Path(tmp).unlink(missing_ok=True)
 hmmfit5a._write_once(cal,(json.dumps(score['calibration'],sort_keys=True,allow_nan=False)+'\n').encode());out={'status':'pass','spec':spec,'forecast_sha256':hmmfit5a.sha(target),'calibration_sha256':hmmfit5a.sha(cal),'E_labels_accessed':False}
 hmmfit5a._write_once(marker,(json.dumps(out,sort_keys=True,allow_nan=False)+'\n').encode());return out
