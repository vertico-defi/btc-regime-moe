"""Frozen Phase 1 and 1B inference from restricted selected tensors only."""
import hashlib,json
from pathlib import Path
import numpy as np
import torch
from scipy.special import expit,logit
ROOT=Path(__file__).resolve().parents[1];EX=ROOT.parent;A=EX/'gate_hierarchical_moe';B=EX/'gate_hierarchical_moe_phase1b_20261219';SEEDS=(42,43,44)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def readj(p):return json.loads(p.read_text())
def tensor_state(path,bindings):
 if sha(path)!=bindings.get(path):raise ValueError('early selected checkpoint binding')
 obj=torch.load(path,map_location='cpu',weights_only=True);state=obj.get('model')
 if not isinstance(state,dict) or any(not isinstance(v,torch.Tensor) or v.dtype!=torch.float32 or not torch.isfinite(v).all() for v in state.values()):raise ValueError('invalid restricted tensors')
 return state
def linear(v,state,prefix):return torch.nn.functional.linear(v,state[prefix+'weight'],state[prefix+'bias'])
def gate(v,state,kind):
 if kind=='constant':z=state['intercept'].reshape(1,1)
 elif kind=='affine':z=linear(v,state,'net.')
 elif kind=='nonlinear':z=linear(torch.tanh(linear(v,state,'net.0.')),state,'net.2.')
 else:raise ValueError('gate kind')
 return torch.sigmoid(z).reshape(-1).numpy()[0]
class Models:
 def __init__(self):
  receipt=readj(ROOT/'receipts/EARLY_MODEL_BINDINGS.json')
  if receipt.get('status')!='pass_pre2026_source_and_selected_early_model_bindings':raise ValueError('early model provenance')
  self.bindings={(EX/('gate_hierarchical_moe' if v['phase']=='phase1' else 'gate_hierarchical_moe_phase1b_20261219')/v['relative_path']):v['sha256'] for v in receipt['selected_files']};self.models={}
  for seed in SEEDS:
   folder=A/'runs/phase1'/f'fold3_seed{seed}';transform=folder/'transforms.json'
   if sha(transform)!=self.bindings.get(transform):raise ValueError('early transform')
   tr=readj(transform);heads={name:tensor_state(folder/(name+'_best.pt'),self.bindings) for name in ('breakout','trend','reversion','free')};gates={name:tensor_state(folder/('gate_'+name+'_best.pt'),self.bindings) for name in ('constant','affine','nonlinear')};extra={}
   for budget in (50,300):
    p=B/'runs'/f'fold3_seed{seed}'/f'budget{budget}'
    for kind in ('affine','nonlinear'):
     for second in ('real','neutral'):
      name=kind+'_'+second;cal=p/(name+'_calibration.json')
      if sha(cal)!=self.bindings.get(cal):raise ValueError('early gate calibration binding')
      extra[(budget,kind,second)]=(tensor_state(p/(name+'_best.pt'),self.bindings),readj(cal))
   self.models[seed]=(tr,heads,gates,extra)
 def predict(self,f,seed,repeat=16):
  if type(repeat) is not int or repeat<1 or repeat>65536:raise ValueError('invalid inference batch')
  tr,heads,gates,extra=self.models[seed];mean=np.asarray(tr['mean']);sd=np.asarray(tr['std']);raw=np.asarray([f['log_v'],abs(f['T']),abs(f['Z'])]);ctx=torch.as_tensor((raw-mean)/sd,dtype=torch.float32).reshape(1,3).repeat(repeat,1);T=torch.full((repeat,1),f['T'],dtype=torch.float32);Z=torch.full((repeat,1),f['Z'],dtype=torch.float32)
  with torch.no_grad():
   rb=torch.sigmoid(linear(ctx,heads['breakout'],'linear.')).reshape(-1).numpy()[0];trend=torch.sigmoid(torch.nn.functional.softplus(heads['trend']['gain'])*T).reshape(-1).numpy()[0];rev=torch.sigmoid(torch.nn.functional.softplus(heads['reversion']['gain'])*(-Z)).reshape(-1).numpy()[0];free=torch.sigmoid(linear(torch.cat((T,Z,ctx),dim=1),heads['free'],'linear.')).reshape(-1).numpy()[0];weights=[np.float64(1),np.float64(0),np.float64(.5)]+[np.float64(gate(ctx,gates[k],k)) for k in ('constant','affine','nonlinear')]
   b=np.float64(rb);directions=[]
   for w in weights+[np.float64(.5)]:
    first=np.float64(free if len(directions)==6 else trend);second=np.float64(free if len(directions)==6 else rev);d=w*first+(1-w)*second;up=b*d;down=b*(1-d);directions.append(float(up/(up+down)))
   bc=tr['breakout_calibration'];bcv=float(expit(bc['slope']*logit(np.clip(np.asarray([rb]),1e-12,1-1e-12))+bc['intercept'])[0]);result={}
   for j,name in enumerate(('trend','reversion','fixed','constant','affine','neural','unrestricted')):
    for mode in ('raw','calibrated'):
     c=tr['direction_calibrations'][j];p=directions[j] if mode=='raw' else float(expit(c['slope']*logit(np.clip(directions[j],1e-12,1-1e-12))+c['intercept']));result[('1',name,mode)]=(float(rb) if mode=='raw' else bcv,p)
   for (budget,kind,second),(state,cal) in extra.items():
    a=gate(ctx,state,kind);p=np.float32(a*trend+(np.float32(1)-a)*(rev if second=='real' else np.float32(.5)))
    for mode in ('raw','calibrated'):
     direction=float(p) if mode=='raw' else float(expit(cal['slope']*logit(np.clip(np.full(repeat,p,dtype=np.float32),1e-12,1-1e-12))+cal.get('intercept',0.))[0]);result[('1B',f'{kind}.{second}.budget{budget}',mode)]=(float(rb) if mode=='raw' else bcv,direction)
  if len(result)!=30 or any(not np.isfinite([b,p]).all() or not (0<=b<=1 and 0<=p<=1) for b,p in result.values()):raise ValueError('early program output')
  return result
