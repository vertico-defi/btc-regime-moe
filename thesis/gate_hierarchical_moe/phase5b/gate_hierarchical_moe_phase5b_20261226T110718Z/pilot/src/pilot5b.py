"""Guarded fold-1, seed-42 real-data prefixes for every registered policy."""
import json,os,subprocess
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import diagnostic_stage5b,fit_stage5b,models5b,replay5b,store5b
from registry5b import Key

def _read(p):
 p=Path(p).absolute()
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing pilot input')
 return json.loads(p.read_text())
class Pilot:
 def __init__(self,root,guard,core):self.root=Path(root).resolve(strict=True);self.guard=guard;self.core=core
 def _inputs(self):
  if self.guard() is not True:raise RuntimeError('lost resource guard')
  stream=self.core.forecasts.run(1,42);t=stream['timestamp'];b=stream['breakout'];pred={p:stream['policies'][:,models5b.POLICIES.index(p)] for p in models5b.POLICIES[:12]};parents={}
  for p in ('OP','OL'):
   k=Key(1,42,p);pred[p]=self.core.scores._legacy(k,t,b)[0];parents[p]=diagnostic_stage5b._account(self.root,k,self.core.rankings.fixture)
  return stream,pred,parents
 def _binding(self,key,days,grid_identity,grid_hashes):
  if key.inherited:
   audit=_read(self.root/'receipts/legacy'/f'{key.name}.json');source={'forecast_commit_sha256':audit['forecast_commit_sha256'],'parent_account_sha256':audit['account_sha256']}
  else:source={'forecast_commit_sha256':fit_stage5b.bytes_sha(self.root/'forecasts/fold1_e42/COMMIT.json')}
  return {'design_sha256':self.core.fits.design_sha,'key':key.name,'days':days,'scope':'pilot_prefix_not_annual','sources':source,'grid_source_identity':list(grid_identity),'grid_month_hashes':grid_hashes}
 def _validate_account(self,key,out,t,b,p,grid,exact,parent,days):
  replay5b.validate(key,t,b,p,grid,exact,out,pilot_days=days)
  if parent is not None:replay5b.compare_prefix(parent,out)
 def _inspect(self,trial,t):
  ctx=getattr(self.guard,'__self__',None)
  if ctx is None or not hasattr(ctx,'fd') or not ctx.guard():raise RuntimeError('physical guard context required for inspector test')
  env=dict(os.environ,PHASE5B_INSPECT_DELEGATE_PID=str(os.getpid()));launcher=self.root/'phase5b_runner/launch.sh';results=[]
  entry=next((k for k,(a,_) in trial.items() if len(a['trades'])),None)
  blocked=next((k for k,(a,_) in trial.items() if np.any((a['calls']!=0)&~a['available'])),None)
  requests=[('entry',entry or Key(1,42,'K6'),None),('abstention',Key(1,42,'ACT6'),None),('blocked',blocked or Key(1,42,'K6'),None),('all',Key(1,42,'K6'),datetime.fromtimestamp(int(t[0])/1000,timezone.utc).isoformat())]
  for event,key,ts in requests:
   args=['bash',str(launcher),'inspect','--fold','1','--bank-seed','42','--policy',key.policy,'--scope','pilot','--event',event,'--last','1']
   if ts:args.extend(('--timestamp',ts))
   p=subprocess.run(args,cwd=self.root,env=env,pass_fds=(ctx.fd,),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=300)
   if p.returncode:raise RuntimeError('pilot inspector failed: '+p.stderr[-3000:])
   result=json.loads(p.stdout)
   if result.get('key')!=key.name or result.get('artifact_scope')!='pilot' or result.get('event')!=event or result.get('count')!=len(result.get('rows',[])) or (event=='entry' and entry is not None and result['count']!=1) or (event=='blocked' and blocked is not None and result['count']!=1) or (event=='all' and result['count']!=1):raise ValueError('pilot inspector result mismatch')
   results.append({'event':event,'policy':key.policy,'count':result['count'],'exact_timestamp_test':ts is not None,'output_sha256':store5b.sha(p.stdout.encode())})
  p=subprocess.run(['bash',str(launcher),'inspect','--fold','3','--bank-seed','42','--policy','K6','--timestamp','2026-01-01T00:00:00Z'],cwd=self.root,env=env,pass_fds=(ctx.fd,),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=30)
  if p.returncode==0 or 'reserved 2026 timestamp is forbidden' not in p.stderr:raise ValueError('reserved inspector timestamp was not rejected')
  return {'status':'pass_pilot_inspector','design_sha256':self.core.fits.design_sha,'checks':results,'reserved_timestamp_rejected':True,'raw_rows_stored':False}
 def run(self):
  self.core.fits._verify_design();design=self.core.fits.design_sha
  for window in ('short','broad'):self.core.rankings.run(1,window)
  stream,pred,parents=self._inputs();t=stream['timestamp'];b=stream['breakout'];grid,ident,hashes,exact,simulator=self.core.parent.market(1);keys=[Key(1,42,p) for p in models5b.POLICIES];boundary=self.root/'pilot/BOUNDARY.json'
  if boundary.exists():
   frozen=_read(boundary);days=frozen['days']
   if frozen.get('status')!='chosen' or frozen.get('design_sha256')!=design or not 7<=days<365 or set(frozen['bindings'])!={k.name for k in keys}:raise ValueError('pilot boundary identity')
   attempts=[days]
  else:
   if any((self.root/'pilot/accounts'/k.name/'COMMIT.json').exists() for k in keys):raise ValueError('pilot account committed before common boundary')
   attempts=range(7,365)
  for days in attempts:
   if self.guard() is not True:raise RuntimeError('lost resource guard')
   bounded=grid[:days*replay5b.DAY//100];trial={};unsettled=False
   for k in keys:
    binding=self._binding(k,days,ident,hashes);folder=self.root/'pilot/accounts'/k.name;out=store5b.verify_arrays(folder,'pilot_account',k.name,binding)
    if out is None:
     try:out=replay5b.replay(k,t,b,pred[k.policy],bounded,exact,simulator,pilot_days=days,parent=parents.get(k.policy))
     except RuntimeError as err:
      if str(err)=='unresolved_position_or_order' and not boundary.exists():unsettled=True;break
      raise
    self._validate_account(k,out,t,b,pred[k.policy],bounded,exact,parents.get(k.policy),days);trial[k]=(out,binding)
   if not unsettled and len(trial)==14:break
  else:raise RuntimeError('no common flat pilot boundary')
  bindings={k.name:v[1] for k,v in trial.items()};boundary_value={'status':'chosen','design_sha256':design,'days':days,'bindings':bindings}
  store5b.put_once(boundary,store5b.encode(boundary_value))
  commits={}
  for k,(out,binding) in trial.items():
   folder=self.root/'pilot/accounts'/k.name
   if store5b.verify_arrays(folder,'pilot_account',k.name,binding) is None:store5b.commit_arrays(folder,'pilot_account',k.name,binding,{n:out[n] for n in replay5b.FIELDS},compress=True)
   saved=store5b.verify_arrays(folder,'pilot_account',k.name,binding);replay5b.compare_recovery(out,saved);commits[k.name]=fit_stage5b.bytes_sha(folder/'COMMIT.json')
  prefix={'status':'pass_pilot_prefixes','design_sha256':design,'days':days,'policy_count':14,'account_commit_sha256':commits,'annual_accounts_counted':0};store5b.put_once(self.root/'pilot/PREFIX_VERIFIED.json',store5b.encode(prefix))
  checks=self._inspect(trial,t);store5b.put_once(self.root/'pilot/INSPECTION_VERIFIED.json',store5b.encode(checks));result={'status':'pass_real_integrated_pilot','design_sha256':design,'policy_count':14,'days':days,'prefix_sha256':fit_stage5b.bytes_sha(self.root/'pilot/PREFIX_VERIFIED.json'),'inspection_sha256':fit_stage5b.bytes_sha(self.root/'pilot/INSPECTION_VERIFIED.json'),'annual_accounts_counted':0};store5b.put_once(self.root/'pilot/INTEGRATED_VERIFIED.json',store5b.encode(result));return result
