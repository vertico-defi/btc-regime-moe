"""Exercise real pilot fit, forecast and account transaction recovery."""
import json,os,selectors,shutil,signal,subprocess,sys,time
from pathlib import Path
import scope6a
import design6a,store6a
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent

def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design=design6a.verify(ROOT);pilot=ROOT/'pilot/INTEGRATED_VERIFIED.json';reference=json.loads(pilot.read_text());prior=ROOT/'pilot/RECOVERY_VERIFIED.json'
 if reference.get('status')!=scope6a.status('pass_real_pilot_all_five_policies') or reference.get('design_sha256')!=design:raise ValueError('real pilot required')
 if prior.exists():
  old=json.loads(prior.read_text())
  if old.get('status')!=scope6a.status('pass_real_fit_forecast_replay_recovery') or old.get('pilot_sha256')!=store6a.sha(pilot.read_bytes()) or old.get('design_sha256')!=design:raise ValueError('stale recovery evidence')
  return old
 base=ROOT/'tmp/recovery';base.mkdir(mode=0o700,parents=True,exist_ok=True);fd=int(os.environ['PHASE6A_LOCK_FD']);cmd=[sys.executable,'-I','-B',str(HERE/'recovery_worker6a.py')];common=dict(os.environ,PHASE6A_RECOVERY_DELEGATE_PID=str(os.getpid()));results=[]
 for index,(stage,event) in enumerate((('fit','gain_write_starting'),('forecast','forecast_write_starting'),('account','account_write_starting'))):
  if guard() is not True:raise RuntimeError('lost resource guard')
  # Each case is a separately marked top-level recovery namespace.
  case=base/('recovery_'+stage+'_'+str(time.time_ns()));case.mkdir(mode=0o700);(case/'RECOVERY_ONLY').write_text('phase6a-disposable-recovery-v1\n');cmd_case=[*cmd,str(case)]
  if index>=1:shutil.copytree(ROOT/'pilot/fits',case/'fits')
  if index>=2:shutil.copytree(ROOT/'pilot/forecasts',case/'forecasts');shutil.copy2(ROOT/'pilot/BOUNDARY.json',case/'BOUNDARY.json')
  env=dict(common,PHASE6A_INTERRUPT_AT=event);p=subprocess.Popen(cmd_case,cwd=HERE.parent,env=env,pass_fds=(fd,),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1);sel=selectors.DefaultSelector();sel.register(p.stdout,selectors.EVENT_READ);seen=[];deadline=time.monotonic()+1800;interrupted=False
  try:
   while time.monotonic()<deadline and p.poll() is None:
    if guard() is not True:raise RuntimeError('lost resource guard')
    for key,_ in sel.select(1):
     line=key.fileobj.readline()
     if not line:continue
     seen.append(line)
     try:v=json.loads(line)
     except json.JSONDecodeError:continue
     if v.get('state')==event:p.send_signal(signal.SIGTERM);interrupted=True;break
    if interrupted:break
   if not interrupted:raise RuntimeError('failed to interrupt '+stage+' at actual atomic boundary')
   code=p.wait(timeout=30)
   if code==0:raise ValueError('interrupted transaction succeeded')
  finally:
   sel.close()
   if p.poll() is None:p.terminate();p.wait(timeout=30)
  (case/'interrupted.log').write_text(''.join(seen));markers={str(x.relative_to(case)):store6a.sha(x.read_bytes()) for x in case.rglob('COMMIT.json')};env=dict(common);env.pop('PHASE6A_INTERRUPT_AT',None)
  resumed=subprocess.run(cmd_case,cwd=HERE.parent,env=env,pass_fds=(fd,),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=3600)
  if resumed.returncode:raise RuntimeError('recovery '+stage+' failed: '+resumed.stdout[-4000:])
  actual=json.loads((case/'INTEGRATED_VERIFIED.json').read_text())
  if actual['accounts']!=reference['accounts'] or actual['days']!=reference['days'] or actual['fit_commit_sha256']!=reference['fit_commit_sha256'] or actual['forecast_commit_sha256']!=reference['forecast_commit_sha256']:raise ValueError('recovered pilot differs from reference '+stage)
  for name,digest in markers.items():
   if store6a.sha((case/name).read_bytes())!=digest:raise ValueError('recovery rewrote a completed commitment')
  completed={str(x.relative_to(case)):store6a.sha(x.read_bytes()) for x in case.rglob('COMMIT.json')};again=subprocess.run(cmd_case,cwd=HERE.parent,env=env,pass_fds=(fd,),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=900)
  if again.returncode or any(k in again.stdout for k in ('gain_write_starting','forecast_write_starting','account_write_starting','real_pilot_replay','synthetic_pilot_replay')) or any(store6a.sha((case/name).read_bytes())!=digest for name,digest in completed.items()):raise ValueError('resume duplicated committed pilot work')
  results.append({'stage':stage,'actual_interrupt_event':event,'interrupted_exit':code,'committed_before':len(markers),'recovered_matches_pilot':True,'second_resume_new_work':0})
  print(json.dumps({'stage':'pilot_recovery','case':stage,'state':'verified'}),flush=True)
 # Corruption is injected only into a disposable copy.
 original=case/'accounts/fold1_e42_P_p20';damaged=case/'corrupt_commit_test';shutil.copytree(original,damaged);binding=json.loads((damaged/'binding.json').read_text());(damaged/'binding.json').write_text('{}\n')
 try:store6a.verify_arrays(damaged,'phase6a_pilot_account','fold1_e42_P_p20',binding)
 except ValueError:pass
 else:raise ValueError('corrupted commitment accepted')
 value={'status':scope6a.status('pass_real_fit_forecast_replay_recovery'),'design_sha256':design,'pilot_sha256':store6a.sha(pilot.read_bytes()),'cases':results,'recovered_matches_pilot':True,'second_resume_new_work':0,'corrupted_commit_rejected':True,'scope':'synthetic_only disposable pilot copies' if scope6a.fixture(ROOT) else 'isolated disposable pilot copies only'};store6a.put_once(prior,store6a.encode(value));return value
