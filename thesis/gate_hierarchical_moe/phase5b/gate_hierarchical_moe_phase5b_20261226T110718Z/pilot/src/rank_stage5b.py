"""Seal pre-E new and historical state-weighted expert rankings."""
import json
from pathlib import Path
import numpy as np
import fit_stage5b,parent5b,ranking5b,store5b,streams5b

P5SCI='7fc0213ebff3e5b5d4bb8cff36223ff8c6db486b97930e902433ea1e07164ba0'
P4SCI='22d7f120d46affa5bc3974d34709fa374d1f5cf8e4cfc15ab6364fa6c23fbda0'
STOP=1767225600000

def posterior(root,fold):
 root=Path(root);p=root.parent/'gate_hierarchical_moe_phase5a_20261225T152253Z';science=p/'SCIENCE_COMPLETE.json'
 if parent5b.sha(science)!=P5SCI:raise ValueError('5A science identity')
 ref=json.loads(science.read_text());name=f'receipts/stages/hmm/fold{fold}.json';stage=p/name
 if parent5b.sha(stage)!=ref['files'][name]:raise ValueError('HMM stage receipt identity')
 entry=json.loads(stage.read_text());base=f'hmm/fold{fold}/'
 for name in ('FILTERED.json','SELECTED.json','filtered.npz','selected.npz'):
  rel=base+name;descriptor=entry['artifacts'][rel];path=p/rel
  if path.stat().st_size!=descriptor['bytes'] or parent5b.sha(path)!=descriptor['sha256']:raise ValueError('HMM artifact identity '+name)
 filtered=json.loads((p/base/'FILTERED.json').read_text());selected=json.loads((p/base/'SELECTED.json').read_text())
 if filtered['status']!='pass_causal_filter' or selected['status']!='selected' or filtered['fold']!=fold or selected['fold']!=fold or filtered['model_sha256']!=parent5b.sha(p/base/'SELECTED.json'):raise ValueError('HMM causal provenance')
 with np.load(p/base/'filtered.npz',allow_pickle=False) as z:t=z['timestamp'];q=z['q']
 with np.load(p/base/'selected.npz',allow_pickle=False) as z:mu=z['mu']
 if t.dtype!=np.int64 or t.ndim!=1 or not len(t) or np.any(np.diff(t)<=0) or np.any(t>=STOP) or q.shape!=(len(t),6) or not np.isfinite(q).all() or np.any((q<0)|(q>1)) or not np.all(np.abs(q.sum(1)-1)<=1e-12) or mu.shape!=(6,2) or not np.isfinite(mu).all():raise ValueError('invalid authenticated posterior')
 return t,q,{'stage_sha256':parent5b.sha(stage),'filtered_sha256':filtered['arrays_sha256'],'selected_sha256':selected['parameters_sha256'],'highest_volatility_state':int(np.argmax(mu[:,0]))}

def legacy_streams(root,fold,seed):
 p=Path(root).parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';science=p/'SCIENCE_COMPLETE.json'
 if parent5b.sha(science)!=P4SCI:raise ValueError('4A science identity')
 ref=json.loads(science.read_text());cell=f'fold{fold}_seed{seed}';name=f'forecasts/{cell}/COMMIT.json';path=p/name
 if parent5b.sha(path)!=ref['files'][name]:raise ValueError('legacy forecast identity')
 commit=json.loads(path.read_text());result={};hashes={}
 for bank in ('B1','B3'):
  folder=p/'models'/cell/'streams'/bank;marker=folder/'COMMIT.json';m=json.loads(marker.read_text())
  if parent5b.sha(marker)!=commit['spec']['expert_stream_commits'][bank] or m.get('status')!='pass' or parent5b.sha(folder/'BC.npz')!=m['sha256']:raise ValueError('legacy B/C stream identity '+bank)
  with np.load(folder/'BC.npz',allow_pickle=False) as z:result[bank]={n:z[n].copy() for n in ('t_B_fit','p_B_fit','t_B_validation','p_B_validation')}
  hashes[bank]={'commit':parent5b.sha(marker),'arrays':m['sha256']}
 return result,hashes

class RankStages:
 def __init__(self,root,guard,fits,fixture=None):
  self.root=Path(root).resolve(strict=True);self.guard=guard;self.fits=fits;self.fixture=fixture
  if fixture is not None:
   import receipt5b
   if receipt5b._scope(self.root)!='synthetic':raise ValueError('fixture ranking parent forbidden in production')
 def posterior(self,fold):return self.fixture.posterior(fold) if self.fixture is not None else posterior(self.root,fold)
 def run(self,fold,window):
  if self.guard() is not True:raise RuntimeError('lost resource guard')
  if fold not in (1,2,3) or window not in ('short','broad'):raise ValueError('ranking scope')
  streams=self.fits.bc_forecasts(fold);data,_=self.fits._load(fold);parts=('B_validation',) if window=='short' else ('B_fit','B_validation');t=np.concatenate([data[p]['t'] for p in parts]);y=np.concatenate([data[p]['y'] for p in parts]);S=np.concatenate([data[p]['S'] for p in parts]);F=np.concatenate([streams5b.select_hits(streams,p,data[p]['t']) for p in parts]);qt,q,qref=self.posterior(fold)
  new=ranking5b.rank(fold,t,F,y,S,qt,q,window);old=[];identities={}
  for seed in (42,43,44):
   if self.guard() is not True:raise RuntimeError('lost resource guard')
   banks,pins=(self.fixture.legacy_streams(fold,seed,data) if self.fixture is not None else legacy_streams(self.root,fold,seed));identities[str(seed)]=pins
   for bank in ('B1','B3'):
    P=[]
    for part in parts:
     bt=banks[bank]['t_'+part];bp=banks[bank]['p_'+part]
     if not np.array_equal(bt,data[part]['t']) or bp.dtype!=np.float64 or bp.shape!=(len(bt),4):raise ValueError('legacy B timestamp alignment')
     P.append(bp)
    P=np.concatenate(P);v=ranking5b.rank(fold,t,P,y,P-.5,qt,q,window)
    for row in v['rows']:row.pop('active_support')
    old.append({'seed':seed,'bank':bank,'result':v})
  key=f'fold{fold}_{window}';binding={'design_sha256':self.fits.design_sha,'bc_commit_sha256':fit_stage5b.bytes_sha(self.fits._folder(fold,'BC')/'COMMIT.json'),'posterior':qref,'legacy_streams':identities,'scope':'pre_E_only'};folder=self.root/'rankings'/key
  value={'status':'pass_pre_E_rankings','fold':fold,'window':window,'new_bank':new,'legacy_banks':old,'legacy_active_support':'not applicable: previous experts have no economic activation definition'}
  prior=store5b.verify(folder,'ranking',key,binding)
  if prior is None:
   if self.guard() is not True:raise RuntimeError('lost resource guard')
   store5b.commit(folder,'ranking',key,binding,value);prior=store5b.verify(folder,'ranking',key,binding)
  if prior!=value:raise ValueError('ranking reconstruction mismatch')
  return value
