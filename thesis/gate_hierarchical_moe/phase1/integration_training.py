"""Chronological shared-head/gate/calibration integration; no simulator access."""
import hashlib,json
from pathlib import Path
import numpy as np,torch
from scipy.special import expit,logit
from phase1_models import Head,Gate,fit_resumable,calibrate,gate_loss
from aggregation import aggregate

def run_fold(frame,raw_context,T,Z,split,seed,outdir,*,epochs=50,interrupt_after_checkpoint=False):
 """frame columns decision_utc_ms, eligible_at_t, label_observed,outcome.
 split has P,A,B,C,E intervals in UTC milliseconds. Arrays aligned to frame.
 Return predictions indexed by E timestamps; all fitting uses purged origins.
 """
 outdir=Path(outdir);outdir.mkdir(parents=True,exist_ok=True)
 ts=frame['decision_utc_ms'].to_numpy();assert np.all(np.diff(ts)>0)
 valid=frame['eligible_at_t'].to_numpy().astype(bool);obs=frame['label_observed'].to_numpy().astype(bool);out=frame['outcome'].to_numpy();raw_context=np.asarray(raw_context);T=np.asarray(T).reshape(-1,1);Z=np.asarray(Z).reshape(-1,1)
 valid &= np.isfinite(raw_context).all(1)&np.isfinite(T[:,0])&np.isfinite(Z[:,0])
 def block(name):
  a,b=split[name];return valid&(ts>=a)&(ts<b)
 p=block('P');mu=raw_context[p].mean(0);sd=np.maximum(raw_context[p].std(0),1e-8);assert np.isfinite(mu).all();c=(raw_context-mu)/sd
 x=[torch.tensor(q,dtype=torch.float32) for q in (c,T,Z)];hit=(out==1)|(out==2);up=(out==1).astype('float32');y=hit.astype('float32');up=torch.tensor(up[:,None]);y=torch.tensor(y[:,None]);
 def supervised(name):
  a,b=split[name];cut=a+int((b-a)*.85);m=block(name)&obs;return m&(ts<cut)&(ts+600200<cut),m&(ts>=cut)&(ts+600200<b)
 atr,ava=supervised('A');btr,bva=supervised('B');cm=block('C')&obs&(ts+600200<split['C'][1]);em=block('E');assert atr.any() and ava.any() and btr.any() and bva.any() and cm.any()
 def loss(m,c,t,z,y):return torch.nn.functional.binary_cross_entropy_with_logits(m(c,t,z),y)
 def arrays(mask,target):return tuple(q[mask] for q in (*x,target))
 def fp(name):
  h=hashlib.sha256();h.update((name+str(seed)+json.dumps(split,sort_keys=True)+str(epochs)).encode())
  for arr in (ts,out,valid,obs,raw_context,T,Z):h.update(np.ascontiguousarray(arr).tobytes())
  for path in (Path(__file__),Path(__file__).with_name('phase1_models.py'),Path(__file__).with_name('aggregation.py')):h.update(path.read_bytes())
  return h.hexdigest()
 heads={}
 for kind in ('breakout','trend','reversion','free'):
  torch.manual_seed(seed);m=Head(kind);mask=atr if kind=='breakout' else atr&hit;v=ava if kind=='breakout' else ava&hit
  if not mask.any() or not v.any():raise ValueError('missing head support '+kind)
  fit_resumable(m,arrays(mask,y if kind=='breakout' else up),arrays(v,y if kind=='breakout' else up),loss,outdir/(kind+'.pt'),fingerprint=fp(kind),seed=seed,epochs=epochs,interrupt_after_checkpoint=interrupt_after_checkpoint);m.eval();m.requires_grad_(False);m.zero_grad(set_to_none=True);heads[kind]=m
 with torch.no_grad():pred={k:torch.sigmoid(m(*x)).numpy().reshape(-1) for k,m in heads.items()}
 head_hashes={k:hashlib.sha256(b''.join(v.detach().numpy().tobytes() for v in m.state_dict().values())).hexdigest() for k,m in heads.items()}
 gates={}
 for kind in ('constant','affine','nonlinear'):
  torch.manual_seed(seed);g=Gate(kind);p1=torch.tensor(pred['trend'][:,None]);p2=torch.tensor(pred['reversion'][:,None]);
  def ga(mask):return (x[0][mask],p1[mask],p2[mask],up[mask])
  if not (btr&hit).any() or not (bva&hit).any():raise ValueError('missing gate support')
  fit_resumable(g,ga(btr&hit),ga(bva&hit),gate_loss,outdir/('gate_'+kind+'.pt'),fingerprint=fp('gate_'+kind),seed=seed,epochs=epochs);g.eval();gates[kind]=g
 assert all(hashlib.sha256(b''.join(v.detach().numpy().tobytes() for v in m.state_dict().values())).hexdigest()==head_hashes[k] and all(p.grad is None and not p.requires_grad for p in m.parameters()) for k,m in heads.items())
 with torch.no_grad():weights={k:g(x[0]).numpy().reshape(-1) for k,g in gates.items()}
 n=len(ts);bcol=pred['breakout'][valid,None];one=np.ones((valid.sum(),1));zero=np.zeros_like(one);fixed=np.full_like(one,.5)
 allocations=[one,zero,fixed]+[weights[k][valid,None] for k in ('constant','affine','nonlinear')]
 directions=[];joints=[]
 for a in allocations:
  joint,braw,d=aggregate(bcol,pred['trend'][valid,None],pred['reversion'][valid,None],one,a);assert np.allclose(joint.sum(1),1) and np.allclose(braw,bcol);full=np.full(n,np.nan);full[valid]=d[:,0];directions.append(full);joints.append(joint)
 joint,braw,d=aggregate(bcol,pred['free'][valid,None],pred['free'][valid,None],one,fixed);assert np.allclose(joint.sum(1),1) and np.allclose(braw,bcol);full=np.full(n,np.nan);full[valid]=d[:,0];directions.append(full);joints.append(joint)
 cb=calibrate(pred['breakout'][cm],y.numpy().reshape(-1)[cm],intercept=True);cd=[calibrate(d[cm&hit],up.numpy().reshape(-1)[cm&hit]) for d in directions]
 def transform(v,cal):return expit(cal['slope']*logit(np.clip(v,1e-12,1-1e-12))+cal['intercept'])
 np.savez_compressed(outdir/'predictions_e.npz',timestamp=ts[em],b=pred['breakout'][em],directions=np.stack([d[em] for d in directions],axis=1),calibrated_b=transform(pred['breakout'][em],cb),calibrated_directions=np.stack([transform(d[em],ca) for d,ca in zip(directions,cd)],axis=1))
 (outdir/'transforms.json').write_text(json.dumps({'mean':mu.tolist(),'std':sd.tolist(),'breakout_calibration':cb,'direction_calibrations':cd,'training_hit_prevalence':float(y.numpy().reshape(-1)[atr].mean())},indent=2))
 return {'timestamp':ts[em],'heads':heads,'gates':gates,'calibration':(cb,cd)}
