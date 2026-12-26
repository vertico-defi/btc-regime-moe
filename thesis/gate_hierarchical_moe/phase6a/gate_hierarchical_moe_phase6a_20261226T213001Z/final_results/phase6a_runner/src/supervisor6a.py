"""Singleton, low-priority guarded Phase 6A launcher and status interface."""
import argparse,ctypes,fcntl,json,os,re,secrets,signal,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];EX=ROOT.parent;KIT=HERE.parent
sys.path.insert(0,str(HERE));import guard4b as g,scope6a
PYTHON=scope6a.production_root(ROOT).parent/'macrohft_benchmark/.venv311/bin/python'
WORKERS={'test':'test_worker6a.py','parent-metadata':'parent_metadata6a.py','parent-manifests':'parent_verify6a.py','parent-hmm':'hmm_parent6a.py','hmm-reconstruct':'hmm_reconstruct6a.py','signal-audit':'signal_audit6a.py','label-audit':'label_audit6a.py','scale-audit':'scales_audit6a.py','f6-control':'f6_control6a.py','breakout-audit':'breakout_audit6a.py','p5c-control':'p5c_control6a.py','p5c-ties':'tie_audit6a.py','publish-progress':'publish_progress6a.py','f6-grid':'f6_grid6a.py','emission-audit':'emission_audit6a.py','inspect':'inspect6a.py','inspection-fixture':'inspection_fixture6a.py','inspection-check':'inspection_check6a.py','fixture-prepare':'fixture_prepare6a.py','synthetic-e2e':'fixture_worker6a.py','resume':'run_worker6a.py','verify':'verify_worker6a.py','publish':'publication_worker6a.py'}
class StrictProbe(g.Probe):
 def read(self):
  try:
   p=self.root/'space_budget.json';v=json.loads(p.read_text())
   if p.is_symlink() or v.get('schema')!='phase5c-fixed-disk-reserve-v1' or type(v.get('reserve_bytes')) is not int or v['reserve_bytes']<15032385536:raise ValueError('reserve')
  except (OSError,ValueError,TypeError):return {'alerts':['disk_budget_unverified'],'warnings':[]}
  x=super().read();x['alerts'].extend('telemetry_gap_'+w for w in x.get('warnings',[]));return x

def main():
 if ROOT.is_symlink() or ROOT.resolve()!=ROOT or (ROOT.parent!=Path.home()/'TradingUni/experiments' and not scope6a.fixture(ROOT)) or Path(sys.executable).resolve()!=PYTHON.resolve() or not __debug__:raise ValueError('unsafe run or interpreter')
 parser=argparse.ArgumentParser();parser.add_argument('command',choices=('status','run',*WORKERS));parser.add_argument('--fixture');parser.add_argument('--self-test',action='store_true');parser.add_argument('--probe-id');args,extra=parser.parse_known_args();os.umask(0o077)
 if args.command=='inspect':
  import inspect6a
  inspect6a.parse(extra)
 elif extra:raise ValueError('unexpected arguments')
 if (args.command=='synthetic-e2e')!=(args.fixture is not None):raise ValueError('synthetic-e2e requires a fixture path')
 if args.fixture is not None:
  fixture=Path(args.fixture).resolve(strict=True)
  if not scope6a.fixture(fixture) or scope6a.production_root(fixture)!=ROOT:raise ValueError('invalid synthetic fixture')
  import design6a
  if design6a.sources(fixture)!=design6a.sources(ROOT):raise ValueError('fixture source changed')
 if args.self_test and args.command not in ('run','resume'):raise ValueError('self-test is only for detached launcher verification')
 if args.probe_id and (not args.self_test or not re.fullmatch(r'[0-9a-f]{24}',args.probe_id)):raise ValueError('invalid launcher probe identity')
 if os.environ.get('PHASE6A_INSPECT_DELEGATE_PID') is not None:
  if args.command!='inspect':raise ValueError('inspection delegate may only inspect')
  import guard_identity6a
  if not guard_identity6a.guarded():raise RuntimeError('invalid inspection guard delegation')
  print(json.dumps(inspect6a.main(extra),sort_keys=True,allow_nan=False),flush=True);return 0
 if args.command=='status':print(json.dumps(g.current(ROOT),indent=2));return 0
 if scope6a.fixture(ROOT):raise ValueError('synthetic shell only accepts verified inspection delegation')
 g._prepare(ROOT)
 if args.command=='run':
  probe=args.probe_id or (secrets.token_hex(12) if args.self_test else None)
  with g._open(ROOT/'start.lock') as startlock:
   fcntl.flock(startlock,fcntl.LOCK_EX|fcntl.LOCK_NB)
   with g._open(ROOT/'guard.lock') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);env=dict(os.environ,PHASE6A_INHERITED_GUARD_FD=str(lock.fileno()));cmd=[str(PYTHON),'-I','-B',str(HERE/'supervisor6a.py'),'resume']
    if args.self_test:cmd+=['--self-test','--probe-id',probe]
    log=g._open(ROOT/'logs/detached-supervisor.log');p=subprocess.Popen(cmd,cwd=KIT,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,pass_fds=(lock.fileno(),));print(json.dumps({'status':'detached_supervisor_started','supervisor_pid':p.pid,'self_test':args.self_test,'probe_id':probe,'log':str(ROOT/'logs/detached-supervisor.log')}),flush=True);return 0
 inherited=os.environ.pop('PHASE6A_INHERITED_GUARD_FD',None)
 if inherited is not None:
  if args.command!='resume':raise ValueError('unexpected inherited lock')
  fd=int(inherited);x=os.fstat(fd);y=(ROOT/'guard.lock').stat(follow_symlinks=False)
  if (x.st_dev,x.st_ino)!=(y.st_dev,y.st_ino):raise ValueError('inherited lock identity')
  lock=os.fdopen(fd,'a',encoding='utf-8',closefd=True)
 else:lock=g._open(ROOT/'guard.lock')
 with lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);stop=[]
  def stopped(sig,frame):stop.append(sig)
  signal.signal(signal.SIGTERM,stopped);signal.signal(signal.SIGINT,stopped);io=g._idle_io();parent=os.getpid()
  def launch():
   def child():
    if ctypes.CDLL(None,use_errno=True).prctl(1,signal.SIGKILL,0,0,0)!=0 or os.getppid()!=parent:os._exit(125)
    os.nice(max(0,15-os.getpriority(os.PRIO_PROCESS,0)))
   identity=g.identity(parent)
   if not identity:raise RuntimeError('supervisor identity')
   env=dict(os.environ,PHASE6A_GUARD_PID=str(parent),PHASE6A_GUARD_TICKS=str(identity['ticks']),PHASE6A_LOCK_FD=str(lock.fileno()));worker_here=fixture/'phase6a_runner/src' if args.command=='synthetic-e2e' else HERE;worker='launcher_selftest6a.py' if args.self_test else WORKERS[args.command];worker_args=extra if args.command=='inspect' else ([args.probe_id] if args.self_test else [])
   if args.self_test and not args.probe_id:raise ValueError('missing probe identity')
   p=subprocess.Popen([*io,str(PYTHON),'-I','-B',str(worker_here/worker),*worker_args],cwd=KIT,stdin=subprocess.DEVNULL,start_new_session=True,preexec_fn=child,env=env,pass_fds=(lock.fileno(),));info=g.identity(p.pid)
   if not info:raise RuntimeError('worker identity')
   p.birth=info['ticks'];return p
  task='launcher-selftest' if args.self_test else args.command
  return g.monitor(StrictProbe(ROOT,EX),g.Journal(ROOT,task,bool(io)),launch,lambda:bool(stop))
if __name__=='__main__':raise SystemExit(main())
