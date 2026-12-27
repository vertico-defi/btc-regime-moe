"""Isolated public pilot entry point. Production enrollment is not implemented."""
import argparse,asyncio,fcntl,hashlib,json,os,signal,sys,time,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE))
import guard4b
from pilot_loop import run_pilot
from pilot_plan import check
from reference_roster import ReferenceRoster
from thin_path import load_candidate
PY=EX/'macrohft_benchmark/.venv311/bin/python';DURATION=2160

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write_new(path,value):
 fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(value,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def safe_folder(folder):
 folder=Path(folder).absolute();base=ROOT/'pilot'
 if base not in folder.parents or folder.resolve()!=folder or folder.parent!=base:raise ValueError('pilot folder outside isolated scope')
 return folder
def prepare():
 plan=check();base=ROOT/'pilot';base.mkdir(mode=0o700,parents=True,exist_ok=True)
 with (base/'plan.lock').open('a+') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  existing=[p for p in base.glob('cohort_*') if p.is_dir() and (p/'plan.json').is_file()]
  if existing:raise ValueError('existing pilot plan requires inspection and resume: '+str(existing[0]))
  folder=base/('cohort_'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())+'_'+uuid.uuid4().hex[:8]);folder.mkdir(mode=0o700);write_new(folder/'plan.json',plan)
 return folder

async def execute_owned(folder):
 from websockets.asyncio.client import connect
 folder=safe_folder(folder);path=folder/'plan.json';recorded=json.loads(path.read_text());current=check()
 for key in ('scope','roster','protocol_sha256','sources_sha256','historical_evidence_sha256','stress_receipt_sha256','stress_audit_sha256','disk_baseline_sha256'):
  if recorded[key]!=current[key]:raise ValueError('pilot plan changed: '+key)
 probe=guard4b.Probe(ROOT,EX);pre=probe.read()
 if pre.get('alerts') or pre.get('warnings'):raise ValueError('pilot prelaunch operational guard is not healthy')
 models=load_candidate();mean,std=models.reference.head[42][:2];signature={'schema':'isolated_pilot_v1','roster':recorded['roster'],'plan_sha256':sha(path),'historical_evidence_sha256':recorded['historical_evidence_sha256'],'sources_sha256':recorded['sources_sha256']};stop=asyncio.Event();loop=asyncio.get_running_loop()
 for sig in (signal.SIGINT,signal.SIGTERM):loop.add_signal_handler(sig,stop.set)
 print(json.dumps({'stage':'pilot_models_ready','pid':os.getpid(),'production':False}),flush=True)
 if (await asyncio.to_thread(sys.stdin.readline)).strip()!='GO' or stop.is_set():raise ValueError('supervisor did not authorize live pilot transition')
 print(json.dumps({'stage':'isolated_public_pilot_started','pid':os.getpid(),'accounts':len(recorded['roster']),'folder':str(folder),'production':False}),flush=True)
 result=await run_pilot(folder,signature,ReferenceRoster(models),recorded['roster'],mean,std,probe,connect,stop,DURATION,max(recorded['prepilot_storage']['drain_bytes'],current['prepilot_storage']['drain_bytes']))
 result.update(scope='isolated_pilot_only',plan_sha256=sha(path),pid=os.getpid());write_new(folder/('session_summary_'+str(time.time_ns())+'.json'),result);print(json.dumps({'stage':'isolated_public_pilot_stopped','status':result['status'],'decisions':result['decisions'],'missed':result['missed'],'accepted_messages':result['feed']['accepted']}),flush=True)

async def execute(folder):
 folder=safe_folder(folder);fd=os.open(folder/'launch.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'a+') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);await execute_owned(folder)

def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 os.umask(0o077);p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));p.add_argument('--folder');a=p.parse_args()
 if a.command=='prepare':
  if a.folder is not None:p.error('--folder is only valid for run')
  print(json.dumps({'status':'pilot_plan_created_not_launched','folder':str(prepare())}));return
 if not a.folder:p.error('run requires an existing --folder')
 asyncio.run(execute(a.folder))
if __name__=='__main__':main()
