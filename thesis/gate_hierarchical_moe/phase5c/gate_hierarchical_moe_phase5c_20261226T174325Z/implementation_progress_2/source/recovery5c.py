"""Interrupt a disposable pilot child and verify deterministic recovery."""
import json,os,selectors,shutil,signal,subprocess,sys,time
from pathlib import Path
import freeze5c,parent_audit5c as auth,store5c
HERE=Path(__file__).resolve().parent
def run(root,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 design=freeze5c.verify(root);pilot=root/'pilot/INTEGRATED_VERIFIED.json';reference=json.loads(pilot.read_text())
 if reference.get('status')!='pass_integrated_real_pilot' or reference.get('design_sha256')!=design:raise ValueError('verified real pilot required')
 prior=root/'pilot/RECOVERY_VERIFIED.json'
 if prior.exists():
  result=json.loads(prior.read_text())
  if result.get('status')!='pass_real_pilot_recovery' or result.get('pilot_sha256')!=auth.sha(pilot) or result.get('design_sha256')!=design:raise ValueError('stale recovery receipt')
  return result
 base=root/'tmp/recovery';base.mkdir(mode=0o700,parents=True,exist_ok=True);target=base/('disposable_'+str(time.time_ns()));target.mkdir(mode=0o700)
 fd=int(os.environ['PHASE5C_LOCK_FD']);env=dict(os.environ,PHASE5C_RECOVERY_DELEGATE_PID=str(os.getpid()));cmd=[sys.executable,'-I','-B',str(HERE/'recovery_worker5c.py'),str(root),str(target)];p=subprocess.Popen(cmd,cwd=HERE.parent,env=env,pass_fds=(fd,),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1);sel=selectors.DefaultSelector();sel.register(p.stdout,selectors.EVENT_READ);seen=[];deadline=time.monotonic()+300;interrupted=False
 try:
  while time.monotonic()<deadline and p.poll() is None:
   if guard() is not True:raise RuntimeError('lost resource guard')
   for key,_ in sel.select(1):
    line=key.fileobj.readline()
    if not line:continue
    seen.append(line)
    try:event=json.loads(line)
    except json.JSONDecodeError:continue
    if event.get('state')=='replay_starting':
     time.sleep(.05)
     if p.poll() is not None:raise RuntimeError('disposable replay finished before interruption')
     p.send_signal(signal.SIGTERM);interrupted=True;break
   if interrupted:break
  if not interrupted:raise RuntimeError('failed to interrupt active disposable pilot replay')
  code=p.wait(timeout=30)
  if code==0:raise ValueError('interrupted pilot unexpectedly succeeded')
 finally:
  sel.close()
  if p.poll() is None:p.terminate();p.wait(timeout=30)
 before={str(x.relative_to(target)):auth.sha(x) for x in target.rglob('COMMIT.json')};log=target/'interrupted.log';store5c.put_once(log,''.join(seen).encode())
 recovered=subprocess.run(cmd,cwd=HERE.parent,env=env,pass_fds=(fd,),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=900)
 if recovered.returncode:raise RuntimeError('pilot recovery failed: '+recovered.stdout[-4000:])
 for name,digest in before.items():
  if auth.sha(target/name)!=digest:raise ValueError('recovery rewrote a completed commitment')
 result=json.loads((target/'INTEGRATED_VERIFIED.json').read_text())
 if result['accounts']!=reference['accounts'] or result['days']!=reference['days']:raise ValueError('recovered pilot differs from verified pilot')
 markers={str(x.relative_to(target)):auth.sha(x) for x in target.rglob('COMMIT.json')};again=subprocess.run(cmd,cwd=HERE.parent,env=env,pass_fds=(fd,),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=900)
 if again.returncode or 'replay_starting' in again.stdout or any(auth.sha(target/name)!=digest for name,digest in markers.items()):raise ValueError('resume duplicated committed pilot work')
 key='fold3_e42_K6N_p20';source=target/'accounts'/key;damaged=target/'corrupt_commit_test';shutil.copytree(source,damaged);binding=json.loads((damaged/'binding.json').read_text());(damaged/'binding.json').write_text('{}\n')
 try:store5c.verify_arrays(damaged,'phase5c_pilot_account',key,binding)
 except ValueError:pass
 else:raise ValueError('corrupted pilot commitment was accepted')
 receipt={'status':'pass_real_pilot_recovery','design_sha256':design,'pilot_sha256':auth.sha(pilot),'interrupted_exit_code':code,'committed_before_interruption':len(before),'recovered_accounts':len(result['accounts']),'recovered_matches_pilot':True,'second_resume_new_replays':0,'corrupted_commit_rejected':True,'scope':'disposable pilot copy; no annual account'};store5c.put_once(prior,store5c.encode(receipt));return receipt
