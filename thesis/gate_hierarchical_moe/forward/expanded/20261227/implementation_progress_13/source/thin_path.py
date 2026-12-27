"""Reference + 6A candidate inference path; never opens sockets or trades."""
import hashlib,json
from pathlib import Path
import numpy as np
from frozen import Frozen
from regime import Filter,predict
import economic
import expanded4a
import crossed
import phase2,phase3more
import entry3d
import regime1e
import early_models
ROOT=Path(__file__).resolve().parents[1];EX=ROOT.parent
P6=EX/'gate_hierarchical_moe_phase6a_20261226T213001Z';P5=EX/'gate_hierarchical_moe_phase5a_20261225T152253Z';SEEDS=(42,43,44)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def load_candidate():
 if sha(P6/'DESIGN_FROZEN.json')!='69979ccc9ae91a4be630d47a684d3fc8938a9b40966bc53d352271516e3e6706' or sha(P6/'review/accepted/phase6a_regime_specialization_review_small.zip')!='0b5642e0aa349db3042c7372962eebae5af96a21e75ee1f44aa621b9feb7c594' or readj(P6/'PHASE6A_COMPLETE.json').get('status')!='PHASE6A_COMPLETE':raise ValueError('Phase 6A identity')
 folder=P6/'fits/fold3';commit=readj(folder/'COMMIT.json');fit=folder/'payload.json'
 if commit['payload_sha256']!=sha(fit) or commit['binding_sha256']!=sha(folder/'binding.json'):raise ValueError('fit binding')
 folder=P5/'hmm/fold3';selected=readj(folder/'SELECTED.json');parameters=folder/'selected.npz'
 if sha(parameters)!=selected['parameters_sha256']:raise ValueError('HMM selected parameters')
 with np.load(parameters,allow_pickle=False) as z:hmm=Filter(z['pi'],z['P'],z['mu'],z['var'],z['mean'],z['std'])
 wide=expanded4a.Models();reference=Frozen(EX.parent);return Candidate(reference,readj(fit),hmm,economic.load(),wide,crossed.Models(wide),phase2.Models(),phase3more.Models(reference),entry3d.Models(),regime1e.Models(),early_models.Models())

def call(b,p,threshold):
 if not all(np.isfinite([b,p,threshold])) or not (0<=b<=1 and 0<=p<=1 and 0<threshold<1):raise ValueError('invalid probability or threshold')
 if b<threshold:return 0,'BREAKOUT'
 if p>=.55:return 1,'LONG'
 if p<=.45:return -1,'SHORT'
 return 0,'DIRECTION'
class Candidate:
 def __init__(self,reference,fit,hmm,econ=None,expanded=None,cross=None,two=None,more3=None,entry=None,early=None,first=None):self.reference=reference;self.fit=fit;self.hmm=hmm;self.econ=econ;self.expanded=expanded;self.cross=cross;self.two=two;self.more3=more3;self.entry=entry;self.early=early;self.first=first
 def infer(self,row):
  t=int(row['timestamp_ms']);q,reset=self.hmm.update(t,row['hmm_emission']);p,heads=predict(row['signals'],self.fit['scale'],q,self.fit);ep,eh=self.econ.predict(row['signals']) if self.econ is not None else ({},None);out={}
  for seed in SEEDS:
   b,cut,context,ref=self.reference.predict(row['original'],seed)
   for name in ('F','A','N','S','Aj','Nj'):
    policy=('3B.' if name in ('Aj','Nj') else '3A.')+name+'.native.e'+str(seed);v=ref[name];c,reason=call(b,v['p'],cut);out[policy]={'breakout':b,'threshold':cut,'direction':v['p'],'joint':[b*v['p'],b*(1-v['p']),1-b],'call':c,'reason':reason,'reference':True}
    out[policy].update(weights=v.get('weights'),experts=v.get('experts'))
    for label,threshold in (('native',cut),('p10',.1),('p15',.15),('p20',.2),('p30',.3),('p40',.4),('p50',.5)):
     c,reason=call(b,v['p'],threshold);out[f'3C.{name}.{label}.e{seed}']={'breakout':b,'threshold':threshold,'direction':v['p'],'joint':[b*v['p'],b*(1-v['p']),1-b],'call':c,'reason':reason,'reference':False}
     out[f'3C.{name}.{label}.e{seed}'].update(weights=v.get('weights'),experts=v.get('experts'))
    if name in ('F','A','N'):
     for label,threshold in (('native',cut),('p20',.2)):
      c,reason=call(b,v['p'],threshold);out[f'3D.{name}.{label}.e{seed}']={'breakout':b,'threshold':threshold,'direction':v['p'],'joint':[b*v['p'],b*(1-v['p']),1-b],'call':c,'reason':reason,'reference':False}
     if self.entry is not None:
      for label,result in self.entry.screen(seed,b,v['p'],cut).items():
       c=result['call'];out[f'3D.{name}.{label}.e{seed}']={'breakout':b,'threshold':cut,'direction':v['p'],'joint':[b*v['p'],b*(1-v['p']),1-b],'call':c,'reason':label.upper(),'entry_screen':result,'reference':False}
    if name in ('Aj','Nj'):
     experts=np.asarray(v['experts'],dtype=np.float64)
     if experts.shape!=(4,) or not np.isfinite(experts).all():raise ValueError('joint bank probabilities')
     eq=float(experts.mean());c,reason=call(b,eq,cut);out[f'3C.{name}_eq.native.e{seed}']={'breakout':b,'threshold':cut,'direction':eq,'joint':[b*eq,b*(1-eq),1-b],'call':c,'reason':reason,'reference':False}
   for j,name in enumerate(('G','GC','H','S','P')):
    c,reason=call(b,float(p[j]),.2);out[f'6A.{name}.p20.e{seed}']={'breakout':b,'threshold':.2,'direction':float(p[j]),'joint':[b*p[j],b*(1-p[j]),1-b],'call':c,'reason':reason,'reference':False}
   if self.econ is not None:
    for phase,names in (('5B',('E1','E2','E3','E4','E5','E6','F4','Z6','F6','K4','K6','ACT6','S')),('5C',('E1','K6','K6N'))):
     for name in names:
      v=ep[name];c,reason=call(b,v,.2);out[f'{phase}.{name}.p20.e{seed}']={'breakout':b,'threshold':.2,'direction':v,'joint':[b*v,b*(1-v),1-b],'call':c,'reason':reason,'reference':False}
   if self.expanded is not None:
    for (condition,arm),v in self.expanded.predict(row,seed,ref).items():
     for screen,threshold in (('native',cut),('p20',.2)):
      pp=v['p'];c,reason=call(b,pp,threshold);out[f'4A.{condition}.{arm}.{screen}.e{seed}']={'breakout':b,'threshold':threshold,'direction':pp,'joint':[b*pp,b*(1-pp),1-b],'call':c,'reason':reason,'reference':False}
      out[f'4A.{condition}.{arm}.{screen}.e{seed}'].update(weights=v.get('weights'),experts=v.get('experts'))
     if self.econ is not None and arm=='F' and condition in ('X1','X3'):
      pp=v['p'];c,reason=call(b,pp,.2);name='OP' if condition=='X1' else 'OL';out[f'5B.{name}.p20.e{seed}']={'breakout':b,'threshold':.2,'direction':pp,'joint':[b*pp,b*(1-pp),1-b],'call':c,'reason':reason,'reference':False}
   if self.cross is not None:
    for (phase,condition,arm,g),v in self.cross.predict(row,q,seed).items():
     pp=v['p'];c,reason=call(b,pp,.2);out[f'{phase}.{condition}.{arm}.p20.e{seed}.g{g}']={'breakout':b,'threshold':.2,'direction':pp,'joint':[b*pp,b*(1-pp),1-b],'call':c,'reason':reason,'reference':False}
     out[f'{phase}.{condition}.{arm}.p20.e{seed}.g{g}'].update(weights=v.get('weights'),experts=v.get('experts'))
   if self.two is not None:
    two=self.two.predict(row,seed)
    for arm,pp in two.items():
     c,reason=call(b,pp,cut);out[f'2.{arm}.native.e{seed}']={'breakout':b,'threshold':cut,'direction':pp,'joint':[b*pp,b*(1-pp),1-b],'call':c,'reason':reason,'reference':False}
    if self.more3 is not None:
     a3,b3=self.more3.predict(row,seed,ref,context,two)
     for phase,items in (('3A',a3),('3B',b3)):
      for arm,pp in items.items():
       c,reason=call(b,pp,cut);out[f'{phase}.{arm}.native.e{seed}']={'breakout':b,'threshold':cut,'direction':pp,'joint':[b*pp,b*(1-pp),1-b],'call':c,'reason':reason,'reference':False}
   if self.early is not None:
    raw,cal=self.early.predict(row['original']);mean,sd,_,w,bias,_=self.reference.head[seed];f=row['original'];z=np.asarray([f['log_v'],abs(f['T']),abs(f['Z'])]);torch=self.reference.torch
    with torch.no_grad():rawb=float(torch.sigmoid(torch.nn.functional.linear(torch.as_tensor((z-mean)/sd,dtype=torch.float32).reshape(1,3),w,bias)).item())
    for phase,arms,modes in (('1E',('P0','P1','P2','Q','QD'),('00','11')),('1F',('P2','Q','QD'),('00','10','01','11'))):
     for arm in arms:
      for mode in modes:
       bb=b if mode[0]=='1' else rawb;pp=(cal if mode[1]=='1' else raw)[arm];c,reason=call(bb,pp,cut);out[f'{phase}.{arm}.{mode}.e{seed}']={'breakout':bb,'threshold':cut,'direction':pp,'joint':[bb*pp,bb*(1-pp),1-bb],'call':c,'reason':reason,'reference':False}
   if self.first is not None:
    for (phase,arm,mode),(bb,pp) in self.first.predict(row['original'],seed).items():
     c,reason=call(bb,pp,cut);out[f'{phase}.{arm}.{mode}.e{seed}']={'breakout':bb,'threshold':cut,'direction':pp,'joint':[bb*pp,bb*(1-pp),1-bb],'call':c,'reason':reason,'reference':False}
  if len(out)!=(183+(18 if self.entry is not None else 0)+(48 if self.econ is not None else 0)+(72 if self.expanded is not None else 0)+(6 if self.econ is not None and self.expanded is not None else 0)+(72 if self.cross is not None else 0)+(27 if self.two is not None else 0)+(39 if self.two is not None and self.more3 is not None else 0)+(66 if self.early is not None else 0)+(90 if self.first is not None else 0)) or any(abs(sum(v['joint'])-1)>1e-12 for v in out.values()):raise ValueError('candidate prediction inventory or simplex')
  return {'scope':'candidate_only_not_enrolled','timestamp_ms':t,'state':q.tolist(),'state_reset':reset,'heads':heads.tolist(),'economic_heads':None if eh is None else eh.tolist(),'predictions':out}
