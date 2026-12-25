"""Synthetic-only annual lock built from actual isolated account outputs."""
import json
from pathlib import Path
import numpy as np
import hmmfit5a,receipt5a
from keys5a import KEYS
REL='receipts/annual/ALL_VERIFIED.json'
def _scope(root):
 root=Path(root).resolve(strict=True)
 if receipt5a._scope(root)!='synthetic':raise ValueError('synthetic lock forbidden in production')
 return root
def _records(root,design):
 root=_scope(root)
 if receipt5a.sha(root/'DESIGN_FROZEN.json')!=design:raise ValueError('synthetic design changed')
 out=[]
 for k in KEYS:
  if k.inherited:p=root/'synthetic_parent/accounts'/k.name;forecast=root/'synthetic_parent/forecasts'/k.name/'COMMIT.json'
  else:p=root/'accounts'/k.name;forecast=root/'forecasts'/k.name/'COMMIT.json'
  marker=p/'COMMIT.json';m=json.loads(marker.read_text());a=p/'account.npz'
  if m.get('sha256')!=receipt5a.sha(a) or not forecast.is_file():raise ValueError('synthetic account commitment mismatch '+k.name)
  with np.load(a,allow_pickle=False) as z:d=z['daily'];ext=z['extrema']
  days=366 if k.year==2024 else 365
  if d.dtype!=np.float64 or d.shape!=(days,) or np.std(d)<=0 or ext.shape!=(5,) or abs(np.prod(1+d)-ext[2])>2e-10:raise ValueError('synthetic nonconstant annual accounting')
  out.append({'key':k.name,'origin':'synthetic','account_commit_sha256':receipt5a.sha(marker),'account_sha256':receipt5a.sha(a),'forecast_commit_sha256':receipt5a.sha(forecast),'days':days})
 return out
def verify(root,design):
 root=_scope(root);p=root/REL;v=json.loads(p.read_text());expected={'accounts':108,'inherited':54,'new':54,'daily':39456}
 if v.get('status')!='verified_synthetic' or v.get('scope')!='synthetic-only' or v.get('design_sha256')!=design or v.get('counts')!=expected or v.get('records')!=_records(root,design):raise ValueError('synthetic annual lock mismatch')
 return {'sha256':receipt5a.sha(p),'design_sha256':design,'counts':expected}
def write(root,design,guard,audit):
 root=_scope(root)
 if guard() is not True:raise RuntimeError('fixture guard missing')
 records=_records(root,design)
 for k in KEYS:
  if guard() is not True or audit(k) is not True:raise ValueError('synthetic account audit failed')
 value={'status':'verified_synthetic','scope':'synthetic-only','design_sha256':design,'counts':{'accounts':108,'inherited':54,'new':54,'daily':39456},'records':records};hmmfit5a._write_once(root/REL,(json.dumps(value,sort_keys=True)+'\n').encode());return verify(root,design)
