"""Exercise and independently check the actual guarded post-production CLI."""
import json,os,subprocess
from datetime import datetime
from pathlib import Path
import numpy as np
import scope5c
import freeze5c,numerics5c,parent_audit5c as auth,parent_accounts5c,store5c
def run(root,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 design=freeze5c.verify(root);lock=root/'receipts/ACCOUNT_LOCK.json'
 if json.loads(lock.read_text()).get('status')!='pass_all_account_lock':raise ValueError('account lock required')
 receipt=root/'receipts/INSPECTION_POST_PRODUCTION.json'
 if receipt.exists():
  v=json.loads(receipt.read_text())
  if v.get('status')!='pass_post_production_inspection' or v.get('design_sha256')!=design or v.get('account_lock_sha256')!=auth.sha(lock):raise ValueError('stale inspection receipt')
  for case in v['cases'].values():
   if auth.sha(root/case['private_log'])!=case['output_sha256']:raise ValueError('inspection output changed')
  return v
 fd=int(os.environ['PHASE5C_LOCK_FD']);env=dict(os.environ,PHASE5C_INSPECT_DELEGATE_PID=str(os.getpid()));fixture=scope5c.fixture(root)
 if fixture:env['PHASE5C_FIXTURE_ROOT']=str(root)
 else:env.pop('PHASE5C_FIXTURE_ROOT',None)
 launcher=(auth.ROOT if fixture else root)/'phase5c_runner/launch.sh';base=['bash',str(launcher),'inspect','--year','2025','--seed','42','--policy','K6N'];cases={}
 def invoke(name,args,expected=0):
  p=subprocess.run(base+args,cwd='/tmp',env=env,pass_fds=(fd,),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=300)
  if p.returncode!=expected:raise RuntimeError('post-production inspection case failed: '+name+' exit='+str(p.returncode)+' '+p.stdout.decode(errors='replace')[-1000:])
  log=root/'logs'/('postinspect_'+name+'.log');store5c.put_once(log,p.stdout);cases[name]={'exit':p.returncode,'private_log':log.relative_to(root).as_posix(),'output_sha256':auth.sha(log)}
  if expected:return None
  text=p.stdout.decode();i=text.find('{')
  if i<0:raise ValueError('inspector JSON missing')
  x,_=json.JSONDecoder().raw_decode(text[i:]);return x
 first=invoke('all',['--event','all','--last','1'])
 if first['count']!=1 or first['scope']!='private pre-2026 historical decisions' or first['year']!=2025 or first['seed']!=42:raise ValueError('post-production inspection identity')
 for name in ('inspector','numerics','parent_audit','parent_accounts'):
  expected={'inspector':'inspect5c.py','numerics':'numerics5c.py','parent_audit':'parent_audit5c.py','parent_accounts':'parent_accounts5c.py'}[name]
  if first['module_origins'][name]!=str(((auth.ROOT if fixture else root)/'phase5c_runner/src'/expected).resolve()):raise ValueError('post-production module origin mismatch')
 row=first['rows'][0];lookup=invoke('timestamp',['--event','all','--timestamp',row['utc']])
 if lookup['count']!=1 or lookup['rows'][0]!=row:raise ValueError('post-production exact timestamp mismatch')
 for event in ('entry','changed-call','veto','blocked','timeout'):
  out=invoke(event,['--event',event,'--last','1'])
  if out['count'] not in (0,1):raise ValueError('invalid filtered output')
  if out['count']:
   r=out['rows'][0];calls=r['raw_calls']
   if event=='entry' and r['trades']['K6N'] is None:raise ValueError('entry filter')
   if event=='timeout' and (r['trades']['K6N'] is None or r['trades']['K6N']['exit_reason']!='timeout'):raise ValueError('timeout filter')
   if event=='blocked' and (calls['K6N']==0 or r['portfolios']['K6N']['available']):raise ValueError('blocked filter')
   if event=='changed-call' and len(set(calls.values()))<2:raise ValueError('changed-call filter')
   if event=='veto' and not ((calls['E1']!=0 and calls['K6N']==0) or (calls['K6N']!=0 and calls['K6']==0)):raise ValueError('veto filter')
 invoke('reserved',['--timestamp','2026-01-01T00:00:00Z'],1)
 if 'reserved 2026 timestamp is forbidden' not in (root/cases['reserved']['private_log']).read_text():raise ValueError('reserved timestamp not rejected')
 ts=int(datetime.fromisoformat(row['utc']).timestamp()*1000);folder=scope5c.parent(root)/'forecasts/fold3_e42';_,_,p=parent_accounts5c.unit(folder,'evaluation_forecast','fold3_e42')
 with np.load(p,allow_pickle=False) as z:
  i=int(np.searchsorted(z['timestamp'],ts));f=z['experts'][i];b=float(z['breakout'][i]);k=float(z['policies'][i,10])
  if int(z['timestamp'][i])!=ts or row['E1_probability']!=float(f[0]) or row['E5_probability']!=float(f[4]) or row['breakout_probability']!=b or row['direction_probabilities']['K6']!=k:raise ValueError('inspector stored forecast mismatch')
  w=np.asarray(row['weights'],dtype=np.float64);neutral=f.copy();neutral[4]=.5;expected=float(np.sum(neutral*w));expected=.5 if np.all(neutral==.5) else expected
  if row['direction_probabilities']['K6N']!=expected:raise ValueError('inspector neutral calculation mismatch')
 for policy in numerics5c.POLICIES:
  key=f'fold3_e42_{policy}_p20'
  if policy=='K6N':
   af=root/'accounts'/key;bnd=json.loads((af/'binding.json').read_text());account=store5c.verify_arrays(af,'phase5c_annual_account',key,bnd)
  else:
   _,_,ap=parent_accounts5c.unit(scope5c.parent(root)/'accounts'/key,'annual_account',key)
   with np.load(ap,allow_pickle=False) as z:account={k:z[k] for k in z.files}
  if account is None:raise ValueError('inspection account absent')
  state=row['portfolios'][policy]
  for field in ('available','orders','position','pending','equity'):
   if state[field]!=account[field][i].item():raise ValueError('inspection saved state mismatch')
  tr=account['trades'];match=tr[tr['index']==i];reported=row['trades'][policy]
  if (len(match)==0)!=(reported is None) or len(match)>1:raise ValueError('inspection trade presence')
  if len(match) and (reported['side']!=int(match[0]['side']) or reported['exit_reason']!=str(match[0]['reason']) or reported['gross_return']!=float(match[0]['ret'])):raise ValueError('inspection saved trade mismatch')
 result={'status':'pass_post_production_inspection','design_sha256':design,'account_lock_sha256':auth.sha(lock),'cases':cases,'independently_checked_saved_arrays':True,'scope':'private individual output remains local'};store5c.put_once(receipt,store5c.encode(result));return result
