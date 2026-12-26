"""Exercise the actual simulator and independent validator on synthetic data."""
import json,sys
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import numpy as np
import bridge5c,numerics5c,parent_audit5c as auth,replay5c,store5c
from registry5c import Key
def main():
 if not auth.guarded():raise RuntimeError('physical resource guard required')
 parent=bridge5c.open_parent(ROOT,auth.guarded);account=bridge5c.simulator_only(parent);lo=int(datetime(2025,1,1,tzinfo=timezone.utc).timestamp()*1000);end=lo+7*86400000;t=lo+60000*np.arange(522725,dtype=np.int64);grid=np.full((end-lo)//100,100.,dtype=np.float64)
 b=np.zeros(len(t),dtype=np.float64);b[t<lo+6*86400000]=.2;f=np.full((len(t),6),.5,dtype=np.float64);f[:,0]=.6;f[:,4]=.4;w=np.array([.8,0,0,0,.2,0],dtype=np.float64);old=np.sum(f*w,axis=1);p,_=numerics5c.probabilities(f,w,b,old);exact=lambda entry,mark:0;out={};fixture=ROOT/'tmp/synthetic_replay';fixture.mkdir(mode=0o700,parents=True,exist_ok=True)
 for j,name in enumerate(numerics5c.POLICIES):
  if not auth.guarded():raise RuntimeError('lost physical resource guard')
  key=Key(3,42,name)
  if name=='K6N':v=replay5c.replay(key,t,b,p[:,j],grid,exact,account,pilot_days=7)
  else:
   n=int(np.searchsorted(t,end));v=account(t[:n],b[:n],p[:n,j],np.ones(n,bool),.2,'p20',lo,end,grid,exact,'F',guard_end=numerics5c.STOP);replay5c.validate(key,t,b,p[:,j],grid,exact,v,pilot_days=7)
  if set(v)==set(replay5c.FIELDS)|{'terminal'}:v={k:v[k] for k in replay5c.FIELDS}
  binding={'scope':'synthetic_only','key':key.name,'days':7};folder=fixture/name;old=store5c.verify_arrays(folder,'synthetic_replay',key.name,binding)
  if old is None:store5c.commit_arrays(folder,'synthetic_replay',key.name,binding,v,compress=True);old=store5c.verify_arrays(folder,'synthetic_replay',key.name,binding)
  replay5c.compare_recovery(v,old);out[name]={'fills':len(v['trades']),'daily_rows':len(v['daily']),'commit_sha256':auth.sha(folder/'COMMIT.json')};print(json.dumps({'policy':name,'state':'synthetic_replay_validated'}),flush=True)
 if not all(x['daily_rows']==7 and x['fills']>0 for x in out.values()):raise ValueError('synthetic replay did not exercise fills')
 result={'status':'pass_synthetic_replay_smoke','scope':'synthetic_only; not a complete connected rehearsal or production evidence','policies':out};store5c.put_once(ROOT/'receipts/SYNTHETIC_REPLAY_SMOKE.json',store5c.encode(result));print(json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':main()
