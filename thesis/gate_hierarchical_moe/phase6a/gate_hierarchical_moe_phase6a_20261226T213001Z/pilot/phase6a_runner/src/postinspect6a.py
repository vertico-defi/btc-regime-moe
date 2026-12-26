"""Exercise the actual guarded inspection shell on locked production accounts."""
import hashlib,json,os,subprocess
from pathlib import Path
import scope6a
import numpy as np
import production6a,store6a
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design,config=production6a.configuration();lock=ROOT/'receipts/ACCOUNT_LOCK.json';v=json.loads(lock.read_text())
 if v.get('status')!=scope6a.status('pass_all_45_accounts_locked') or v.get('design_sha256')!=design:raise ValueError('account lock required')
 receipt=ROOT/'receipts/POST_PRODUCTION_INSPECTION.json'
 if receipt.exists():
  old=json.loads(receipt.read_text())
  if old.get('status')!=scope6a.status('pass_post_production_inspection') or old.get('account_lock_sha256')!=sha(lock):raise ValueError('stale post-inspection evidence')
  return old
 fd=int(os.environ['PHASE6A_LOCK_FD']);env=dict(os.environ,PHASE6A_INSPECT_DELEGATE_PID=str(os.getpid()));launcher=ROOT/'phase6a_runner/launch.sh';base=['bash',str(launcher),'inspect','--year','2025','--seed','42','--policy','P','--compare','G'];cases={}
 def invoke(name,args,exitcode=0):
  p=subprocess.run(base+args,cwd='/tmp',env=env,pass_fds=(fd,),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=300)
  if p.returncode!=exitcode:raise RuntimeError('inspection '+name+' exit='+str(p.returncode)+' '+p.stdout.decode(errors='replace')[-1000:])
  log=ROOT/'logs'/('postinspect_'+name+'.log');store6a.put_once(log,p.stdout);cases[name]={'exit':p.returncode,'output_sha256':sha(log),'private_log':str(log.relative_to(ROOT))}
  if exitcode:return None
  text=p.stdout.decode();i=text.find('{')
  if i<0:raise ValueError('inspection JSON missing')
  out=json.JSONDecoder().raw_decode(text[i:])[0]
  if out.get('scope')!='locked_phase6a_historical_accounts' or out.get('module_origin')!=str((ROOT/'phase6a_runner/src/inspect6a.py').resolve()):raise ValueError('inspection origin')
  return out
 last=invoke('all',['--event','all','--last','1'])
 if last['count']!=1:raise ValueError('inspection has no historical row')
 row=last['rows'][0];same=invoke('timestamp',['--event','all','--timestamp',row['utc']])
 if same['count']!=1 or same['rows'][0]!=row:raise ValueError('exact timestamp inspection mismatch')
 for event in ('entry','abstention','changed-call','veto','flip','blocked','timeout','fallback'):
  out=invoke(event,['--event',event,'--last','1'])
  if out['count'] not in (0,1):raise ValueError('invalid filtered output')
  if out['count']:
   x=out['rows'][0];p=x['arms']['P'];g=x['arms']['G'];pc=p['raw_call'];gc=g['raw_call']
   if event=='entry' and p['trade'] is None:raise ValueError('entry filter')
   if event=='abstention' and pc!=0:raise ValueError('abstention filter')
   if event=='changed-call' and pc==gc:raise ValueError('changed-call filter')
   if event=='veto' and not (pc==0 and gc!=0):raise ValueError('veto filter')
   if event=='flip' and pc*gc!=-1:raise ValueError('flip filter')
   if event=='blocked' and (pc==0 or p['available']):raise ValueError('blocked filter')
   if event=='timeout' and (p['trade'] is None or p['trade']['reason']!='timeout'):raise ValueError('timeout filter')
 invoke('reserved',['--timestamp','2026-01-01T00:00:00Z'],1)
 if 'reserved 2026 timestamp is forbidden' not in (ROOT/cases['reserved']['private_log']).read_text():raise ValueError('reserved timestamp not rejected')
 ff=ROOT/'forecasts/fold3';fb=json.loads((ff/'binding.json').read_text());forecasts=store6a.verify_arrays(ff,'phase6a_forecast','fold3',fb)
 if forecasts is None:raise ValueError('inspection forecast commitment')
 t=forecasts['timestamp'];i=int(np.searchsorted(t,row['timestamp_ms']))
 if i>=len(t) or int(t[i])!=row['timestamp_ms']:raise ValueError('inspection timestamp')
 for name,j in (('P',4),('G',0)):
  arm=row['arms'][name];folder=ROOT/'accounts'/f'fold3_e42_{name}_p20';binding=json.loads((folder/'binding.json').read_text());account=store6a.verify_arrays(folder,'phase6a_annual_account',f'fold3_e42_{name}_p20',binding)
  if account is None or arm['probability']!=float(forecasts['probabilities'][i,j]) or arm['raw_call']!=int(account['calls'][i]) or arm['available']!=bool(account['available'][i]) or arm['wealth']!=float(account['equity'][i]):raise ValueError('inspection stored array mismatch '+name)
 out={'status':scope6a.status('pass_post_production_inspection'),'design_sha256':design,'config_sha256':config,'account_lock_sha256':sha(lock),'cases':cases,'reference_timestamp_utc':row['utc'],'clean_working_directory':True,'independent_saved_array_checks':'pass','reserved_timestamp':'rejected'};store6a.put_once(receipt,store6a.encode(out));return out
