"""Synthetic-only authenticated inputs and real inherited account fixtures."""
import json,os
from pathlib import Path
import numpy as np
import hmmfit5a,paired5a,receipt5a
from fixture_parent5a import ms
from keys5a import KEYS

def read(p):return json.loads(Path(p).read_text())
class Initial:
 def __init__(self,root,guard,parent):self.root=Path(root).resolve(strict=True);self.guard=guard;self.parent=parent
 def _guard(self):
  if self.guard() is not True or receipt5a._scope(self.root)!='synthetic':raise RuntimeError('fixture guard/scope lost')
 def _auth_check(self,step,payload,root):
  self._guard();r=read(root/'receipts/synthetic_inputs.json')
  if r.get('status')!='pass_synthetic_inputs' or r.get('scope')!='synthetic-only' or r.get('clock_sha256')!=receipt5a.sha(root/'data/hmm_emissions.npz'):raise ValueError('synthetic input commitment')
 def authenticate(self,step,prior):
  self._guard();out=self.root/'data/hmm_emissions.npz';out.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
  if not out.exists():
   pieces=[]
   for year in range(2022,2026):
    for month in range(1,13):pieces.extend(ms(year,month)+86400000+np.arange(3,dtype=np.int64)*60000)
   for fold in (1,2,3):
    year=2022+fold
    pieces.extend(ms(year-1,8)+np.arange(8,dtype=np.int64)*60000);pieces.extend(ms(year-1,10)+24*86400000+np.arange(8,dtype=np.int64)*60000);pieces.extend(ms(year-1,11)+np.arange(8,dtype=np.int64)*60000);pieces.extend(ms(year)+np.arange(20,dtype=np.int64)*60000)
   t=np.unique(np.asarray(pieces,dtype=np.int64));rng=np.random.default_rng(550);raw=rng.normal(size=(len(t),2)).astype(np.float64)
   with out.open('xb') as f:np.savez(f,timestamp=t,raw=raw);f.flush();os.fsync(f.fileno())
  with np.load(out,allow_pickle=False) as z:t=z['timestamp'];raw=z['raw']
  if not len(t) or np.any(np.diff(t)<=0) or t[0]<ms(2022) or t[-1]>=ms(2026) or raw.shape!=(len(t),2) or not np.isfinite(raw).all():raise ValueError('synthetic clock')
  hmmfit5a._write_once(self.root/'receipts/hmm_clock_join.json',(json.dumps({'status':'pass_synthetic_clock','output_sha256':receipt5a.sha(out),'rows':len(t)},sort_keys=True)+'\n').encode())
  hmmfit5a._write_once(self.root/'receipts/synthetic_inputs.json',(json.dumps({'status':'pass_synthetic_inputs','scope':'synthetic-only','clock_sha256':receipt5a.sha(out),'rows':len(t)},sort_keys=True)+'\n').encode())
  receipt5a.commit(self.root,step,prior,artifacts=['receipts/synthetic_inputs.json','receipts/hmm_clock_join.json','data/hmm_emissions.npz'],metadata={'scope':'synthetic-only'},scientific_check=self._auth_check)
 def _inherit_check(self,step,payload,root):
  self._guard();k=step.key;p=root/'synthetic_parent/accounts'/k.name;m=read(p/'COMMIT.json');f=root/'synthetic_parent/forecasts'/k.name;fm=read(f/'COMMIT.json')
  if not k.inherited or m.get('status')!='pass_synthetic_inherited' or m.get('key')!=k.name or m.get('sha256')!=receipt5a.sha(p/'account.npz') or fm.get('key')!=k.name or fm.get('sha256')!=receipt5a.sha(f/'forecast.npz'):raise ValueError('synthetic inherited commitment')
 def inherit(self,step,prior):
  self._guard();k=step.key;self.parent.prepare_control(k);p=f'synthetic_parent/accounts/{k.name}';f=f'synthetic_parent/forecasts/{k.name}';receipt5a.commit(self.root,step,prior,artifacts=[p+'/COMMIT.json',p+'/account.npz',f+'/COMMIT.json',f+'/forecast.npz'],metadata={'scope':'synthetic-only'},scientific_check=self._inherit_check)
 def _control_check(self,step,payload,root):
  self._guard();v=read(root/'receipts/synthetic_control.json')
  if v.get('status')!='pass_synthetic_control' or v.get('scope')!='synthetic-only' or v.get('D0_off')!=0.0 or v.get('accounts')!=54 or v.get('nonconstant_paths')!=54:raise ValueError('synthetic known-answer control mismatch')
 def control(self,step,prior):
  self._guard();cube=np.full((1096,3,3,2),np.nan);parts=(slice(0,365),slice(365,731),slice(731,1096));nonconstant=0;count=0
  for k in KEYS:
   if not k.inherited:continue
   with np.load(self.root/'synthetic_parent/accounts'/k.name/'account.npz',allow_pickle=False) as z:d=z['daily']
   cube[parts[k.fold-1],(42,43,44).index(k.e),(42,43,44).index(k.g),('A','N').index(k.arm)]=d;nonconstant+=int(np.std(d)>0);count+=1
  sh=paired5a.sharpe(cube,0);gap=sh[:,: ,1]-sh[:,: ,0];point=float(gap[paired5a.OFF].mean())
  if not np.isfinite(cube).all() or point!=0 or count!=54 or nonconstant!=54:raise ValueError('synthetic controls not nonconstant or known answer differs')
  hmmfit5a._write_once(self.root/'receipts/synthetic_control.json',(json.dumps({'status':'pass_synthetic_control','scope':'synthetic-only','D0_off':point,'accounts':count,'nonconstant_paths':nonconstant},sort_keys=True)+'\n').encode())
  receipt5a.commit(self.root,step,prior,artifacts=['receipts/synthetic_control.json'],metadata={'scope':'synthetic-only'},scientific_check=self._control_check)
 def check(self,step,prior):
  fn={'authenticate':self._auth_check,'inherit':self._inherit_check,'control':self._control_check}.get(step.op)
  if fn is None:raise ValueError('unknown synthetic initial stage')
  return receipt5a.read_verified(self.root,step,prior,scientific_check=fn)
