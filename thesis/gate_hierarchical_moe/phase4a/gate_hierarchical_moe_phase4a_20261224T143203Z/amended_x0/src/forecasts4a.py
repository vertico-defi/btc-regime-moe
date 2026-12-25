"""Frozen-bank Phase 4A mixtures and scoring-only calibration."""
import numpy as np
import torch
from mixture4a import aggregate
from training4a import logits
from phase1_models_ref4a import calibrate

BANK={'X0':'B0','X1':'B1','X2':'B1','X3':'B3'}
def directional(views,banks,gates,x0=None):
 with torch.no_grad():
  probs={name:x0['P'] if name=='B0' and x0 is not None else torch.sigmoid(torch.from_numpy(logits(banks[name],views[condition][0]))).numpy() for name,condition in [('B0','X0'),('B1','X1'),('B3','X3')]}
 output={}
 for cond in ('X0','X1','X2','X3'):
  expertp=probs[BANK[cond]];h=views[cond][1];n=len(h)
  if expertp.shape!=(n,4):raise ValueError('forecast shape mismatch')
  for arm in ('F','A','N'):
   if cond=='X2' and arm=='F':output[(cond,arm)]=output[('X1','F')];continue
   if arm=='F':w=np.full_like(expertp,.25)
   elif cond=='X0' and x0 is not None:w=x0[arm]
   else:
    gate=gates[(cond,arm)];gate.eval()
    with torch.no_grad():w=torch.softmax(gate(torch.from_numpy(np.ascontiguousarray(h))),dim=1).numpy()
   if not np.allclose(w.sum(axis=1),1.,rtol=0,atol=1e-12):raise ValueError('gate weights do not sum to one')
   p=np.sum(expertp*w,axis=1)
   if not np.isfinite(p).all() or np.any(p<expertp.min(axis=1)-1e-12) or np.any(p>expertp.max(axis=1)+1e-12):raise ValueError('mixture convex hull failure')
   output[(cond,arm)]={'P':expertp,'weights':w,'p':p}
 return output

def routed(views,banks,gates,breakout,x0=None):
 b=np.asarray(breakout,dtype=np.float64)
 if b.ndim!=1 or not np.isfinite(b).all() or np.any((b<0)|(b>1)):raise ValueError('invalid inherited breakout')
 base=directional(views,banks,gates,x0);output={}
 for key,item in base.items():
  if key==('X2','F'):output[key]=output[('X1','F')];continue
  if len(item['p'])!=len(b):raise ValueError('breakout clock mismatch')
  p,j=aggregate(item['P'],item['weights'],b)
  if not np.array_equal(p,item['p']):raise ValueError('mixture arithmetic changed')
  output[key]={**item,'joint':j,'B':b}
 if output[('X1','F')] is not output[('X2','F')]:raise AssertionError('fixed bank alias failure')
 return output

def calibrations(forecasts,labels,mask):
 y=np.asarray(labels,dtype=np.float64);mask=np.asarray(mask,dtype=bool)
 if y.ndim!=1 or mask.shape!=y.shape or not np.isin(y[mask],[0.,1.]).all():raise ValueError('bad calibration target')
 result={}
 for cond in ('X0','X1','X2','X3'):
  for arm in ('F','A','N'):
   if (cond,arm)==('X2','F'):result[(cond,arm)]=result[('X1','F')];continue
   p=forecasts[(cond,arm)]['p']
   if p.shape!=y.shape:raise ValueError('calibration clock mismatch')
   item=calibrate(p[mask],y[mask],intercept=False,penalty=1e-4)
   if not np.isfinite(item['slope']) or item['slope']<=0 or item['intercept']!=0:raise ValueError('invalid scoring-only calibration')
   result[(cond,arm)]=item
 return result
