"""Interrupt disposable real-pilot operations and compare resumed results."""
import ctypes,io,json,os,select,shutil,signal,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
import fit_stage5b,replay5b,store5b,streams5b
from registry5b import Key

def _read(p):
 p=Path(p).absolute()
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing recovery input')
 return json.loads(p.read_text())
class Recovery:
 def __init__(self,root,guard,core):self.root=Path(root).resolve(strict=True);self.guard=guard;self.core=core
 def _inputs(self):
  if self.guard() is not True:raise RuntimeError('lost resource guard')
  pilot=_read(self.root/'pilot/INTEGRATED_VERIFIED.json');design=self.core.fits.design_sha
  if pilot.get('status')!='pass_real_integrated_pilot' or pilot.get('design_sha256')!=design:raise ValueError('verified pilot required')
  days=pilot['days'];data,_=self.core.fits._load(1);heads=self.core.fits.heads(1);expert=next((x['expert'] for x in heads if x['active']>0),1);stream=self.core.forecasts.run(1,42);bc=self.core.fits.bc_forecasts(1);B=data['B_fit'];F=streams5b.select_hits(bc,'B_fit',B['t']);grid,identity,hashes,_,_=self.core.parent.market(1);bounded=grid[:days*replay5b.DAY//100]
  arrays={'A_S':data['A_fit']['S'],'A_y':data['A_fit']['y'],'V_S':data['A_validation']['S'],'V_y':data['A_validation']['y'],'B_F':F,'B_y':B['y'],'t':stream['timestamp'],'b':stream['breakout'],'p':stream['policies'][:,10],'grid':bounded};out=io.BytesIO();np.savez(out,**arrays);payload=out.getvalue();folder=self.root/'pilot/recovery';source=folder/'inputs.npz';store5b.put_once(source,payload)
  binding={'schema':'phase5b-recovery-input-v1','design_sha256':design,'pilot_sha256':fit_stage5b.bytes_sha(self.root/'pilot/INTEGRATED_VERIFIED.json'),'input_sha256':store5b.sha(payload),'expert':expert,'days':days,'grid_source_identity':list(identity),'grid_month_hashes':hashes};store5b.put_once(folder/'INPUT_BINDING.json',store5b.encode(binding));return source,binding
 def _child(self,kind,mode,source,folder):
  ctx=getattr(self.guard,'__self__',None)
  if ctx is None or not hasattr(ctx,'fd') or not ctx.guard():raise RuntimeError('physical guard context required for recovery')
  env=dict(os.environ,PHASE5B_RECOVERY_DELEGATE_PID=str(os.getpid()));args=[sys.executable,'-I','-B',str(Path(__file__).parent/'recovery_worker5b.py'),kind,mode,str(source),str(folder)]
  owner=os.getpid()
  def child():
   if ctypes.CDLL(None,use_errno=True).prctl(1,signal.SIGKILL,0,0,0)!=0 or os.getppid()!=owner:os._exit(125)
  proc=subprocess.Popen(args,cwd=self.root,env=env,pass_fds=(ctx.fd,),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,preexec_fn=child)
  if mode=='interrupt':
   ready,_,_=select.select([proc.stdout],[],[],60)
   if not ready:
    proc.kill();out,err=proc.communicate(timeout=10);raise RuntimeError('recovery child did not reach '+kind+': '+err[-2000:]+' '+out[-1000:])
   line=proc.stdout.readline()
   if line.strip()!='EXECUTION_REACHED':
    out,err=proc.communicate(timeout=30);raise RuntimeError('recovery child failed before interruption '+kind+': '+line+err[-2000:]+out[-1000:])
   os.kill(proc.pid,signal.SIGTERM);out,err=proc.communicate(timeout=30)
   if proc.returncode!=-signal.SIGTERM:raise ValueError('disposable recovery child was not interrupted')
   return {'signal':'SIGTERM','reached_actual_operation':True,'returncode':proc.returncode}
  try:out,err=proc.communicate(timeout=900)
  except subprocess.TimeoutExpired:
   proc.kill();proc.communicate(timeout=30);raise RuntimeError('disposable recovery child timed out: '+kind)
  if proc.returncode:raise RuntimeError('recovery resume failed '+kind+': '+err[-4000:]+' '+out[-1000:])
  obj=json.loads(out.strip().splitlines()[-1])
  if obj!={'status':'completed','kind':kind}:raise ValueError('recovery child result')
  return obj
 def _check(self,kind,folder,binding):
  if kind=='expert':
   value=store5b.verify(folder,'recovery_expert','expert',binding);expected=self.core.fits.head(1,binding['expert'])
   if value!=expected:raise ValueError('recovered expert differs from pilot fit')
  elif kind=='allocation':
   value=store5b.verify(folder,'recovery_allocation','allocation',binding);expected=self.core.fits.allocation(1,6)
   if value!=expected:raise ValueError('recovered allocation differs from pilot fit')
  else:
   value=store5b.verify_arrays(folder,'recovery_replay','replay',binding);key=Key(1,42,'K6');p=self.root/'pilot/accounts'/key.name;pb=_read(p/'binding.json');expected=store5b.verify_arrays(p,'pilot_account',key.name,pb)
   if value is None or expected is None:raise ValueError('missing recovered replay')
   replay5b.compare_recovery(value,expected)
  return True
 def _corruption_test(self,binding):
  source=self.root/'pilot/recovery/expert';base=self.root/'tmp';base.mkdir(exist_ok=True)
  with tempfile.TemporaryDirectory(prefix='phase5b-corrupt-',dir=base) as td:
   dest=Path(td)/'copy';shutil.copytree(source,dest);p=dest/'payload.json';p.write_bytes(p.read_bytes()+b' ')
   try:store5b.verify(dest,'recovery_expert','expert',binding)
   except ValueError:return True
   raise ValueError('corrupted disposable recovery commitment was accepted')
 def run(self):
  self.core.fits._verify_design();source,binding=self._inputs();base=self.root/'pilot/recovery';records={}
  for kind in ('expert','allocation','replay'):
   if self.guard() is not True:raise RuntimeError('lost resource guard')
   folder=base/kind;interrupted=base/(kind+'_INTERRUPTED.json')
   if interrupted.exists():
    value=_read(interrupted)
    if value.get('status')!='pass_actual_interruption' or value.get('input_binding_sha256')!=fit_stage5b.bytes_sha(base/'INPUT_BINDING.json') or value.get('kind')!=kind or value.get('returncode')!=-signal.SIGTERM:raise ValueError('interruption evidence changed')
   else:
    if (folder/'COMMIT.json').exists():raise ValueError('recovery commit exists without interruption evidence')
    result=self._child(kind,'interrupt',source,folder)
    if (folder/'COMMIT.json').exists():raise ValueError('interrupted disposable operation committed unexpectedly')
    value={'status':'pass_actual_interruption','kind':kind,'input_binding_sha256':fit_stage5b.bytes_sha(base/'INPUT_BINDING.json'),**result};store5b.put_once(interrupted,store5b.encode(value))
   if not (folder/'COMMIT.json').exists():self._child(kind,'resume',source,folder)
   self._check(kind,folder,binding);records[kind]={'interrupted_sha256':fit_stage5b.bytes_sha(interrupted),'recovered_commit_sha256':fit_stage5b.bytes_sha(folder/'COMMIT.json'),'matches_pilot':True}
  self._corruption_test(binding);result={'status':'pass_real_recovery','design_sha256':self.core.fits.design_sha,'pilot_sha256':fit_stage5b.bytes_sha(self.root/'pilot/INTEGRATED_VERIFIED.json'),'input_sha256':binding['input_sha256'],'operations':records,'corrupted_commit_rejected':True};store5b.put_once(self.root/'pilot/RECOVERY_VERIFIED.json',store5b.encode(result));return result
