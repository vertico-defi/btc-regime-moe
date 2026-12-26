"""Exercise the actual guarded inspector before the scientific design freeze."""
import json,os,subprocess
from datetime import datetime
from pathlib import Path
import numpy as np
import numerics5c,parent_audit5c as auth,parent_accounts5c,scope5c,store5c
def run(root,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 if (root/'DESIGN_FROZEN.json').exists():raise ValueError('pre-freeze inspection must precede design freeze')
 fixture=scope5c.fixture(root);fd=int(os.environ['PHASE5C_LOCK_FD']);env=dict(os.environ,PHASE5C_INSPECT_DELEGATE_PID=str(os.getpid()));launcher=auth.ROOT/'phase5c_runner/launch.sh'
 if fixture:env['PHASE5C_FIXTURE_ROOT']=str(root)
 else:env.pop('PHASE5C_FIXTURE_ROOT',None)
 base=['bash',str(launcher),'inspect','--year','2024','--seed','42','--policy','K6N'];cases={}
 def invoke(name,args,expected=0):
  p=subprocess.run(base+args,cwd='/tmp',env=env,pass_fds=(fd,),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=300)
  if p.returncode!=expected:raise RuntimeError('pre-freeze inspection '+name+' exit='+str(p.returncode)+' '+p.stdout.decode(errors='replace')[-1000:])
  log=root/'logs'/('prefreeze_v2_'+name+'.log');store5c.put_once(log,p.stdout);cases[name]={'exit':p.returncode,'output_sha256':auth.sha(log),'private_log':log.relative_to(root).as_posix()}
  if expected:return None
  text=p.stdout.decode();i=text.find('{')
  if i<0:raise ValueError('inspection JSON missing')
  return json.JSONDecoder().raw_decode(text[i:])[0]
 synthetic=invoke('synthetic',['--event','all','--synthetic'])
 if synthetic['scope']!='synthetic-only' or synthetic['count']!=3 or abs(synthetic['rows'][0]['direction_probabilities']['K6N']-.58)>1e-14 or abs(synthetic['rows'][0]['direction_probabilities']['K6']-.62)>1e-14:raise ValueError('synthetic inspector result')
 inherited=invoke('inherited',['--event','entry','--last','1'])
 if inherited['count']!=1 or inherited['rows'][0]['trades']['K6N'] is None:raise ValueError('inherited inspection missing entry')
 row=inherited['rows'][0];lookup=invoke('timestamp',['--event','all','--timestamp',row['utc']])
 if lookup['count']!=1 or lookup['rows'][0]!=row:raise ValueError('exact timestamp mismatch')
 for event in ('changed-call','veto','blocked','timeout'):
  out=invoke(event,['--event',event,'--last','1'])
  if out['count'] not in (0,1):raise ValueError('invalid filtered output')
  if out['count']:
   r=out['rows'][0];calls=r['raw_calls']
   if event=='timeout' and (r['trades']['K6N'] is None or r['trades']['K6N']['exit_reason']!='timeout'):raise ValueError('timeout filter')
   if event=='blocked' and (calls['K6N']==0 or r['portfolios']['K6N']['available']):raise ValueError('blocked filter')
   if event=='changed-call' and len(set(calls.values()))<2:raise ValueError('changed-call filter')
   if event=='veto' and not ((calls['E1']!=0 and calls['K6N']==0) or (calls['K6N']!=0 and calls['K6']==0)):raise ValueError('veto filter')
 invoke('reserved',['--timestamp','2026-01-01T00:00:00Z'],1)
 if 'reserved 2026 timestamp is forbidden' not in (root/cases['reserved']['private_log']).read_text():raise ValueError('reserved timestamp not rejected')
 origins={'inspector':'inspect5c.py','numerics':'numerics5c.py','parent_audit':'parent_audit5c.py','parent_accounts':'parent_accounts5c.py'}
 for name,path in origins.items():
  if inherited['module_origins'][name]!=str((auth.ROOT/'phase5c_runner/src'/path).resolve()):raise ValueError('inspector module origin')
 ts=int(datetime.fromisoformat(row['utc']).timestamp()*1000);parent=scope5c.parent(root);folder=parent/'forecasts/fold2_e42';_,_,p=parent_accounts5c.unit(folder,'evaluation_forecast','fold2_e42')
 with np.load(p,allow_pickle=False) as z:
  i=int(np.searchsorted(z['timestamp'],ts))
  if int(z['timestamp'][i])!=ts or row['E1_probability']!=float(z['experts'][i,0]) or row['E5_probability']!=float(z['experts'][i,4]) or row['breakout_probability']!=float(z['breakout'][i]) or row['direction_probabilities']['K6']!=float(z['policies'][i,10]):raise ValueError('inspector saved forecast mismatch')
 for policy in ('E1','K6'):
  key=f'fold2_e42_{policy}_p20';_,_,ap=parent_accounts5c.unit(parent/'accounts'/key,'annual_account',key)
  with np.load(ap,allow_pickle=False) as z:
   for field in ('available','orders','position','pending','equity'):
    if row['portfolios'][policy][field]!=z[field][i].item():raise ValueError('inspector saved state mismatch')
   trades=z['trades'];m=trades[trades['index']==i];reported=row['trades'][policy]
   if (len(m)==0)!=(reported is None) or len(m)>1 or (len(m) and (reported['side']!=int(m[0]['side']) or reported['exit_reason']!=str(m[0]['reason']) or reported['gross_return']!=float(m[0]['ret']))):raise ValueError('inspector saved trade mismatch')
 if row['portfolios']['K6N']!=row['portfolios']['K6'] or row['trades']['K6N']!=row['trades']['K6']:raise ValueError('inherited alias inspection')
 receipt={'status':'pass_pre_freeze_actual_inspector_cases','scope':'synthetic_only' if fixture else 'production_inherited_and_synthetic','cases':cases,'module_sources_sha256':{k:auth.sha(auth.ROOT/'phase5c_runner/src'/v) for k,v in origins.items()},'clean_working_directory':True,'limits':'Pre-freeze cases only; post-production 2025 inspection remains required.'};store5c.put_once(root/'receipts/INSPECTION_PRE_FREEZE_V2.json',store5c.encode(receipt))
 independent={'status':'pass_pre_freeze_inspection_against_saved_arrays','scope':'synthetic_only' if fixture else 'production_inherited','private_output_sha256':cases['inherited']['output_sha256'],'forecast_commit_sha256':auth.sha(folder/'COMMIT.json'),'accounts_checked':2,'alias_checked':True};store5c.put_once(root/'receipts/INSPECTION_PRE_FREEZE_INDEPENDENT_V2.json',store5c.encode(independent));return receipt
