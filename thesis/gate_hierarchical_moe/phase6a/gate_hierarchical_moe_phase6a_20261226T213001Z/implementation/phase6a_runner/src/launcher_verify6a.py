"""Exercise the actual detached shell launcher without market/model operations."""
import fcntl,json,os,secrets,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));import design6a,store6a
launcher=ROOT/'phase6a_runner/launch.sh';probe=secrets.token_hex(12);base=['bash',str(launcher)]
def invoke(args):return subprocess.run(base+args,cwd='/tmp',text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
p=invoke(['run','--self-test','--probe-id',probe])
if p.returncode:raise RuntimeError('detached probe failed: '+p.stderr+p.stdout)
started=json.loads(p.stdout);pid=started['supervisor_pid'];folder=ROOT/'tmp/launcher_probes'/probe
end=time.monotonic()+180
while not (folder/'STARTED.json').is_file():
 if time.monotonic()>end:raise TimeoutError('probe worker did not start')
 time.sleep(.5)
worker=json.loads((folder/'STARTED.json').read_text())
if worker['guard_pid']!=pid:raise ValueError('detached guard identity mismatch')
duplicate=invoke(['run','--self-test','--probe-id',secrets.token_hex(12)])
if duplicate.returncode==0:raise ValueError('duplicate supervisor was allowed')
while not (folder/'FINISHED.json').is_file():
 if time.monotonic()>end:raise TimeoutError('probe worker did not finish')
 time.sleep(.5)
finished=json.loads((folder/'FINISHED.json').read_text())
if finished['worker_pid']!=worker['worker_pid']:raise ValueError('probe worker changed')
while True:
 try:
  with (ROOT/'guard.lock').open('a') as f:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
  break
 except BlockingIOError:
  if time.monotonic()>end:raise TimeoutError('guard lock not released')
  time.sleep(.5)
s=invoke(['status'])
if s.returncode:raise ValueError('status command failed')
value={'status':'pass_actual_detached_launcher','source_sha256':design6a.sources(ROOT),'supervisor_pid':pid,'worker_pid':worker['worker_pid'],'probe_id':probe,'started_sha256':design6a.sha(folder/'STARTED.json'),'finished_sha256':design6a.sha(folder/'FINISHED.json'),'duplicate_exit':duplicate.returncode,'guard_lock_released':True,'working_directory':'/tmp','scope':'operational metadata only; no market or model operations'}
store6a.put_once(ROOT/'receipts/DETACHED_LAUNCHER_TEST_V2.json',store6a.encode(value));print(json.dumps(value,sort_keys=True),flush=True)
