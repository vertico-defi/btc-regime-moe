"""Gated cohort entry point; no launch is authorized without all pilot proofs.

This component does not install a service or certify later-cohort admission.
The current prerequisite gate deliberately rejects incomplete implementation.
"""
import argparse,asyncio,fcntl,hashlib,json,os,signal,sys,time,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE))
import guard4b
from cohort_loop import run_cohorts
from pilot_entry import write_new
from production_plan import check,sha
from reference_roster import ReferenceRoster
from thin_path import load_candidate
PY=EX/'macrohft_benchmark/.venv311/bin/python'

def safe_folder(folder):
 folder=Path(folder).absolute();base=ROOT/'runtime'
 if folder.parent!=base or folder.resolve()!=folder:raise ValueError('production folder outside isolated scope')
 return folder

def prepare(pilot_folder):
 plan=check(pilot_folder);base=ROOT/'runtime';base.mkdir(mode=0o700,parents=True,exist_ok=True)
 fd=os.open(base/'prepare.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'a+') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  if any(p.is_dir() and (p/'production_plan.json').exists() for p in base.glob('cohort_*')):raise ValueError('existing production plan requires recovery, not duplication')
  folder=base/('cohort_'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())+'_'+uuid.uuid4().hex[:8]);folder.mkdir(mode=0o700);write_new(folder/'production_plan.json',plan)
  write_new(folder/'pilot_path.json',{'pilot_folder':str(Path(pilot_folder).absolute())})
 return folder

async def execute_owned(folder):
 from websockets.asyncio.client import connect
 folder=safe_folder(folder);pilot=json.loads((folder/'pilot_path.json').read_text())['pilot_folder'];current=check(pilot);plan=folder/'production_plan.json'
 if plan.is_symlink() or json.loads(plan.read_text())!=current:raise ValueError('production prerequisites changed')
 probe=guard4b.Probe(ROOT,EX);sample=probe.read()
 if sample.get('alerts') or sample.get('warnings'):raise ValueError('production prelaunch guard is not healthy')
 models=load_candidate();mean,std=models.reference.head[42][:2];signature={'schema':'isolated_production_v1','pilot_folder':pilot,'production_plan_sha256':sha(plan),'roster':current['roster']};recipe=hashlib.sha256(json.dumps(current['roster'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
 initial={'cohort_id':folder.name,'roster':current['roster'],'recipe_sha256':recipe,'verification_sha256':sha(plan),'initial_wealth':10000};stop=asyncio.Event();loop=asyncio.get_running_loop()
 for sig in (signal.SIGINT,signal.SIGTERM):loop.add_signal_handler(sig,stop.set)
 print(json.dumps({'stage':'production_models_ready','pid':os.getpid()}),flush=True)
 if (await asyncio.to_thread(sys.stdin.readline)).strip()!='GO' or stop.is_set():raise ValueError('supervisor did not authorize production transition')
 result=await run_cohorts(folder,signature,'production',initial,ReferenceRoster(models),mean,std,probe,connect,stop,drain_bytes=current['storage']['drain_bytes'])
 write_new(folder/('session_summary_'+str(time.time_ns())+'.json'),{'scope':'production_paper_only','pid':os.getpid(),**result});print(json.dumps({'stage':'production_worker_stopped','status':result['status'],'decisions':result['decisions'],'missed':result['missed']}),flush=True)
 if result['status']!='production_drained':raise RuntimeError('production stopped without a clean drain')

async def execute(folder):
 folder=safe_folder(folder);fd=os.open(folder/'launch.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'a+') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);await execute_owned(folder)

def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 os.umask(0o077);p=argparse.ArgumentParser();p.add_argument('command',choices=('prepare','run'));p.add_argument('--folder');p.add_argument('--pilot-folder');a=p.parse_args()
 if a.command=='prepare':
  if not a.pilot_folder or a.folder:p.error('prepare requires --pilot-folder only')
  print(json.dumps({'status':'production_plan_created_not_launched','folder':str(prepare(a.pilot_folder))}));return
 if not a.folder or a.pilot_folder:p.error('run requires --folder only')
 asyncio.run(execute(a.folder))
if __name__=='__main__':main()
