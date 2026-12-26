"""Pre-freeze actual-shell inspection and independent reference checks."""
import hashlib,json,os,subprocess
from pathlib import Path
import numpy as np
import core6a,design6a,scope6a,store6a
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 if (ROOT/'DESIGN_FROZEN.json').exists():raise ValueError('pre-freeze inspection must precede design freeze')
 source=design6a.sources(ROOT);identity=hashlib.sha256(json.dumps(source,sort_keys=True).encode()).hexdigest();logbase=ROOT/'logs/preinspect'/identity;logbase.mkdir(mode=0o700,parents=True,exist_ok=True);fd=int(os.environ['PHASE6A_LOCK_FD']);env=dict(os.environ,PHASE6A_INSPECT_DELEGATE_PID=str(os.getpid()));launcher=ROOT/'phase6a_runner/launch.sh';base=['bash',str(launcher),'inspect','--year','2024','--seed','42','--policy','P','--compare','G'];cases={}
 def invoke(name,args,exitcode=0):
  p=subprocess.run(base+args,cwd='/tmp',env=env,pass_fds=(fd,),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=300)
  if p.returncode!=exitcode:raise RuntimeError('pre-freeze inspection '+name+' exit='+str(p.returncode)+' '+p.stdout.decode(errors='replace')[-1000:])
  log=logbase/(name+'.log');store6a.put_once(log,p.stdout);cases[name]={'exit':p.returncode,'output_sha256':sha(log),'private_log':str(log.relative_to(ROOT))}
  if exitcode:return None
  text=p.stdout.decode();i=text.find('{')
  if i<0:raise ValueError('missing inspector JSON')
  out=json.JSONDecoder().raw_decode(text[i:])[0]
  if out.get('module_origin')!=str((ROOT/'phase6a_runner/src/inspect6a.py').resolve()):raise ValueError('inspection module origin')
  return out
 path=ROOT/'tmp/synthetic_inspection/case.json';marker=json.loads((path.parent/'COMMIT.json').read_text());fixture=json.loads(path.read_text())
 if marker.get('scope')!='synthetic_only' or marker.get('sha256')!=sha(path) or fixture.get('scope')!='synthetic_only':raise ValueError('synthetic fixture commitment')
 x=np.asarray([r['signal'] for r in fixture['rows']]);q=np.asarray([r['state_probability'] for r in fixture['rows']]);g=np.ones((6,6))*2;g[:,1]=0;_,p=core6a.predict(x,q,g);_,baseprob=core6a.global_heads(x,np.ones(6),np.ones(6))
 for i,row in enumerate(fixture['rows']):
  if row['P_probability']!=float(p[i]) or row['G_probability']!=float(baseprob[i]):raise ValueError('synthetic fixture calculation')
 for name,event in (('synthetic_all','all'),('synthetic_changed','changed-call'),('synthetic_veto','veto'),('synthetic_blocked','blocked'),('synthetic_empty','timeout')):
  result=invoke(name,['--synthetic-fixture','--event',event,'--last','10']);expected=[r for r in fixture['rows'] if event in r['events']]
  if result.get('scope')!='synthetic_only' or result.get('rows')!=expected or result.get('count')!=len(expected):raise ValueError('synthetic shell case '+name)
 timestamp=invoke('synthetic_timestamp',['--synthetic-fixture','--event','all','--timestamp','2024-01-01T00:01:00Z'])
 if timestamp['count']!=1 or timestamp['rows'][0]!=fixture['rows'][1]:raise ValueError('synthetic exact timestamp')
 reference=invoke('reference',['--reference','F6','--event','entry','--last','1'])
 if reference.get('scope')!='authenticated_parent_F6_reference' or reference.get('count')!=1:raise ValueError('parent reference entry')
 row=reference['rows'][0];same=invoke('reference_timestamp',['--reference','F6','--event','all','--timestamp',row['utc']])
 if same['count']!=1 or same['rows'][0]!=row:raise ValueError('reference exact timestamp')
 parent=scope6a.parent5b(ROOT);folder=parent/'forecasts/fold2_e42';commit=json.loads((folder/'COMMIT.json').read_text())
 if commit['arrays_sha256']!=sha(folder/'arrays.npz') or commit['binding_sha256']!=sha(folder/'binding.json'):raise ValueError('reference forecast commitment')
 with np.load(folder/'arrays.npz',allow_pickle=False) as z:
  t=z['timestamp'];i=int(np.searchsorted(t,row['timestamp_ms']))
  if i>=len(t) or int(t[i])!=row['timestamp_ms'] or row['breakout']!=float(z['breakout'][i]) or row['direction_probability']!=float(z['policies'][i,8]) or row['signals']!=z['signals'][i].tolist():raise ValueError('reference forecast independent check')
 folder=parent/'accounts/fold2_e42_F6_p20';commit=json.loads((folder/'COMMIT.json').read_text())
 if commit['arrays_sha256']!=sha(folder/'arrays.npz') or commit['binding_sha256']!=sha(folder/'binding.json'):raise ValueError('reference account commitment')
 with np.load(folder/'arrays.npz',allow_pickle=False) as z:
  if row['raw_call']!=int(z['calls'][i]) or row['available']!=bool(z['available'][i]) or row['equity']!=float(z['equity'][i]):raise ValueError('reference account independent check')
 invoke('bad_timestamp',['--timestamp','not-a-time'],1);invoke('reserved',['--year','2025','--timestamp','2026-01-01T00:00:00Z'],1)
 if 'reserved 2026 timestamp is forbidden' not in (ROOT/cases['reserved']['private_log']).read_text():raise ValueError('reserved timestamp not rejected')
 out={'status':'pass_actual_shell_inspection','scope':'synthetic_only' if scope6a.fixture(ROOT) else 'production','source_sha256':source,'cases':cases,'fixture_sha256':sha(path),'reference_forecast_commit_sha256':sha(parent/'forecasts/fold2_e42/COMMIT.json'),'reference_account_commit_sha256':sha(parent/'accounts/fold2_e42_F6_p20/COMMIT.json'),'clean_working_directory':True,'independent_saved_array_checks':'pass','reserved_timestamp':'rejected'};store6a.put_once(ROOT/'receipts/PRE_FREEZE_INSPECTION.json',store6a.encode(out));return out
