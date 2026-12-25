"""Synthetic-only known-answer diagnostics using the production reducers."""
import json
from pathlib import Path
import numpy as np
import expert_diagnostics5a,hmmfit5a,reachability5a,receipt5a,regime_diagnostics5a,trade_diagnostics5a
from keys5a import Key
from fixture_parent5a import ms

def read(p):return json.loads(Path(p).read_text())
def run(root,core,verify_lock):
 root=Path(root).resolve(strict=True)
 if receipt5a._scope(root)!='synthetic' or core.guard() is not True:raise ValueError('synthetic diagnostics scope/guard')
 locked=verify_lock(root,core.design());states=[];banks=[];room=[];matching=[];trades=[]
 with np.load(root/'data/hmm_emissions.npz',allow_pickle=False) as z:rt=z['timestamp'];raw=z['raw']
 for f in (1,2,3):
  qsha,qt,q=core.posterior(f);idx=np.searchsorted(rt,qt);folder=root/'hmm'/f'fold{f}'
  if not np.array_equal(rt[idx],qt):raise ValueError('synthetic state clock')
  with np.load(folder/'filtered.npz',allow_pickle=False) as z:reset=z['reset'].copy()
  with np.load(folder/'selected.npz',allow_pickle=False) as z:theta=tuple(z[n].copy() for n in ('pi','P','mu','var'))
  states.append(regime_diagnostics5a.summarize(f,qt,raw[idx],q,reset,theta));ranking=read(folder/'B_VALIDATION_RANKINGS.json');rank={x['upstream_seed']:x['rows'] for x in ranking['banks']}
  for e in (42,43,44):
   E=core.parent.evaluation(core.prior_key(f,e,e,'X1','A'));lab=core.parent.labels(E.t,ms(2022+f),ms(2023+f),ms(2023+f));qi=np.searchsorted(qt,lab['timestamp']);pos=np.searchsorted(E.t,lab['timestamp'])
   if not np.array_equal(qt[qi],lab['timestamp']) or not np.array_equal(E.t[pos],lab['timestamp']):raise ValueError('synthetic posterior/label join')
   b=expert_diagnostics5a.summarize(lab['timestamp'],E.P[pos],q[qi],lab['outcome'],lab['observed'],E.b[pos],E.b[pos]>=.2,rank[e]);banks.append({'fold':f,'upstream_seed':e,**b})
   for g in (42,43,44):
    values={}
    for c in ('X1','X1H'):
     for a in ('A','N'):
      k=Key(f,e,g,c,a);fp=root/('synthetic_parent/forecasts' if k.inherited else 'forecasts')/k.name/'forecast.npz';ap=root/('synthetic_parent/accounts' if k.inherited else 'accounts')/k.name/'account.npz'
      with np.load(fp,allow_pickle=False) as z:w=z['weights'].copy();p=z['p'].copy()
      with np.load(ap,allow_pickle=False) as z:account={n:z[n].copy() for n in z.files}
      if not np.array_equal(np.sum(E.P*w,axis=1),p):raise ValueError('synthetic mixture mismatch')
      values[c,a]=(w,p,account);trades.append({'key':k.name,**trade_diagnostics5a.summarize(E.t,account)})
    for a in ('A','N'):
     w0,_,left=values['X1',a];wh,_,right=values['X1H',a];r=reachability5a.calculate(E.P,w0,wh,E.b);reachable=int(r['reachable'].sum());changed=int(r['changed'].sum())
     if reachable or changed:raise ValueError('identical synthetic experts must leave no action room')
     room.append({'fold':f,'upstream_seed':e,'gate_seed':g,'arm':a,'eligible':len(E.t),'p20':int(r['screen'].sum()),'reachable':reachable,'both_sides':int(r['both_sides'].sum()),'threshold_only':int(r['threshold_only'].sum()),'actual_changed':changed,'changed_over_reachable':None})
     matching.append({'fold':f,'upstream_seed':e,'gate_seed':g,'comparison':'X1H_minus_X1_'+a,**trade_diagnostics5a.compare(E.t,left,right)})
    for c in ('X1','X1H'):matching.append({'fold':f,'upstream_seed':e,'gate_seed':g,'comparison':c+'_N_minus_A',**trade_diagnostics5a.compare(E.t,values[c,'A'][2],values[c,'N'][2])})
 if len(states)!=3 or len(banks)!=9 or len(room)!=54 or len(matching)!=108 or len(trades)!=108 or any(p['direction_disagreement']!=0 for b in banks for p in b['pairs']):raise ValueError('synthetic diagnostic known-answer failure')
 result={'status':'pass_post_lock_diagnostics','scope':'synthetic-only','design_sha256':core.design(),'annual_lock_sha256':locked['sha256'],'counts':{'state_folds':3,'unique_banks':9,'expert_pairs':54,'routing_comparisons':54,'trade_comparisons':108,'accounts':108},'states':states,'expert_banks':banks,'routing_room':room,'trade_matching':matching,'trade_summary':trades,'predecessor_diversity_control':{'scope':'synthetic-known-answer','direction_disagreement_mean':0.0}}
 target=root/'review/diagnostics/AGGREGATE.json';hmmfit5a._write_once(target,(json.dumps(result,sort_keys=True,allow_nan=False)+'\n').encode());return {'path':str(target.relative_to(root)),'sha256':receipt5a.sha(target)}
