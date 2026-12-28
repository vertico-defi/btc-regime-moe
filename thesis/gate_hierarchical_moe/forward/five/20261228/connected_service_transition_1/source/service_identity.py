"""Read-only systemd, process-birth and writer-lock identity observation.

No method controls a service or acquires its lock. An observation does not
authorize retirement, establish a safe account boundary or resolve dependants.
"""
import os,stat,subprocess
from pathlib import Path
from flock_ownership import held

PROPERTIES=('Id','LoadState','ActiveState','SubState','MainPID','ControlGroup','FragmentPath','ExecMainStartTimestampMonotonic','UnitFileState')

def unit_state(unit):
 if not isinstance(unit,str) or not unit.endswith('.service') or '/' in unit or unit.startswith('-'):raise ValueError('invalid user service name')
 args=['systemctl','--user','show',unit]
 for key in PROPERTIES:args.extend(('-p',key))
 p=subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=5)
 if p.returncode:raise RuntimeError('cannot read user service identity')
 pairs=[line.split('=',1) for line in p.stdout.splitlines() if '=' in line]
 if len(pairs)!=len(PROPERTIES) or {k for k,_ in pairs}!=set(PROPERTIES):raise ValueError('ambiguous service metadata')
 return dict(pairs)

def proc_identity(pid):
 if type(pid) is not int or pid<=0:raise ValueError('invalid process identity')
 root=Path('/proc')/str(pid);st=root.stat()
 raw=(root/'stat').read_text();fields=raw.rsplit(')',1)[1].split()
 cmd=(root/'cmdline').read_bytes().split(b'\0');args=[os.fsdecode(x) for x in cmd if x]
 return {'pid':pid,'uid':st.st_uid,'state':fields[0],'ticks':int(fields[19]),'cwd':os.readlink(root/'cwd'),'args':args}

def owner_is_held(path,pid):
 path=Path(path).absolute()
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  a=os.fstat(fd);b=path.stat(follow_symlinks=False)
  if not stat.S_ISREG(a.st_mode) or a.st_uid!=os.getuid() or a.st_nlink!=1 or (a.st_dev,a.st_ino)!=(b.st_dev,b.st_ino):return False
  expected=(os.major(a.st_dev),os.minor(a.st_dev),a.st_ino);matches=[]
  for line in Path('/proc/locks').read_text().splitlines():
   fields=line.split()
   if len(fields)!=8 or fields[1:4]!=['FLOCK','ADVISORY','WRITE'] or fields[4]!=str(pid) or fields[6:]!=['0','EOF']:continue
   major,minor,inode=fields[5].split(':');matches.append((int(major,16),int(minor,16),int(inode)))
  c=os.fstat(fd);d=path.stat(follow_symlinks=False)
  return expected in matches and (c.st_dev,c.st_ino,c.st_nlink)==(a.st_dev,a.st_ino,1) and (d.st_dev,d.st_ino,d.st_nlink)==(a.st_dev,a.st_ino,1)
 finally:os.close(fd)

def observe(unit,working_dir,required_args,lock_path,*,fragment=None):
 """Verify a stable active service and its own already-held lock, read-only."""
 before=unit_state(unit)
 if before['Id']!=unit or before['LoadState']!='loaded' or before['ActiveState']!='active' or before['SubState']!='running':raise ValueError('service is not confirmed active')
 if fragment is not None and before['FragmentPath']!=str(Path(fragment)):raise ValueError('service unit path differs')
 pid=int(before['MainPID']);first=proc_identity(pid)
 if not isinstance(required_args,(tuple,list)) or not required_args or any(not isinstance(a,str) or not a for a in required_args):raise ValueError('invalid expected process arguments')
 if first['uid']!=os.getuid() or first['state'] not in ('R','S','D','I') or first['cwd']!=str(Path(working_dir)) or first['args'][-len(required_args):]!=list(required_args):raise ValueError('service process identity differs')
 if not owner_is_held(lock_path,pid):raise ValueError('service writer lock is not confirmed')
 second=proc_identity(pid);after=unit_state(unit)
 if before!=after or second['state'] not in ('R','S','D','I') or any(first[k]!=second[k] for k in ('pid','uid','ticks','cwd','args')):raise ValueError('service identity changed during observation')
 return {'status':'active_writer_identity_and_lock_verified_only','unit':unit,'pid':pid,'start_ticks':first['ticks'],'unit_start_monotonic':before['ExecMainStartTimestampMonotonic'],'lock_owner_verified':True,'limitations':['Read-only identity observation; not a retirement authorization.','A subsequent state change requires a fresh observation.']}

def observe_original(root):
 root=Path(root).absolute();legacy=root/'experiments/gate_moe_forward'
 if root!=Path.home()/'TradingUni':raise ValueError('unexpected original workspace')
 return observe('gate-moe-paper.service',legacy,('monitor.py','paper'),legacy/'paper_state/writer.lock',fragment=Path.home()/'.config/systemd/user/gate-moe-paper.service')

def matching_writers(working_dir,required_args):
 """Find same-user writers by exact working directory and argument suffix."""
 if not isinstance(required_args,(tuple,list)) or not required_args or any(not isinstance(a,str) or not a for a in required_args):raise ValueError('invalid expected process arguments')
 found=[]
 for path in Path('/proc').iterdir():
  if not path.name.isdigit():continue
  try:
   if path.stat().st_uid!=os.getuid():continue
   # The authenticated original and synthetic writers are Python processes.
   # Avoid reading arguments or working directories of unrelated services.
   if (path/'comm').read_text().strip() not in ('python','python3','python3.11'):continue
   cwd=os.readlink(path/'cwd')
   if cwd!=str(Path(working_dir)):continue
   args=[os.fsdecode(x) for x in (path/'cmdline').read_bytes().split(b'\0') if x]
   if args[-len(required_args):]!=list(required_args):continue
   found.append(int(path.name))
  except (FileNotFoundError,ProcessLookupError):continue
 return sorted(found)

def check_inactive(state,unit,require_disabled,fragment):
 if type(require_disabled) is not bool:raise ValueError('invalid unit policy')
 if state['Id']!=unit or state['ActiveState']!='inactive' or state['SubState']!='dead' or state['MainPID']!='0':raise ValueError('original service not confirmed inactive')
 if require_disabled and (state['LoadState']!='loaded' or state['UnitFileState']!='disabled'):raise ValueError('original unit autostart not confirmed disabled')
 if fragment is not None and state['FragmentPath']!=str(Path(fragment)):raise ValueError('service unit path differs')

def observe_retired(unit,working_dir,required_args,lock,*,require_disabled,fragment=None):
 """Read-only inactive-service and held-lease check, never a final receipt."""
 def check_lock():
  if not held(lock.path,lock.file,lock.identity,lock.pid):raise ValueError('exclusive writer lease is not confirmed')
 before=unit_state(unit);check_inactive(before,unit,require_disabled,fragment);check_lock()
 if matching_writers(working_dir,required_args):raise ValueError('unexpected original writer remains')
 after=unit_state(unit);check_inactive(after,unit,require_disabled,fragment);check_lock()
 if before!=after or matching_writers(working_dir,required_args):raise ValueError('service or writer changed during observation')
 return {'status':'inactive_service_and_exclusive_lock_verified_only','unit':unit,'owner_pid':lock.pid,'unit_file_state':before['UnitFileState'],'limitations':['Read-only state observation; not a retirement authorization or final checkpoint verification.','The lease and service state must continue to be monitored.']}

def observe_retired_external(unit,working_dir,required_args,lock_path,owner_pid,owner_ticks,worker_cwd,worker_args,*,require_disabled,fragment=None):
 """Verify another known worker owns the lock, without acquiring it."""
 if type(owner_pid) is not int or owner_pid<=0 or type(owner_ticks) is not int or owner_ticks<0 or not isinstance(worker_args,(tuple,list)) or not worker_args or any(not isinstance(a,str) or not a for a in worker_args):raise ValueError('invalid successor process identity')
 def check_owner():
  info=proc_identity(owner_pid)
  if info['uid']!=os.getuid() or info['ticks']!=owner_ticks or info['state'] not in ('R','S','D','I') or info['cwd']!=str(Path(worker_cwd)) or info['args'][-len(worker_args):]!=list(worker_args) or not owner_is_held(lock_path,owner_pid):raise ValueError('successor process or external lease is unverified')
  return info
 before=unit_state(unit);check_inactive(before,unit,require_disabled,fragment);first=check_owner()
 if matching_writers(working_dir,required_args):raise ValueError('unexpected original writer remains')
 after=unit_state(unit);check_inactive(after,unit,require_disabled,fragment);second=check_owner()
 if before!=after or any(first[k]!=second[k] for k in ('pid','uid','ticks','cwd','args')) or matching_writers(working_dir,required_args):raise ValueError('service or lease owner changed during observation')
 return {'status':'inactive_service_and_exclusive_lock_verified_only','unit':unit,'owner_pid':owner_pid,'unit_file_state':before['UnitFileState'],'limitations':['Read-only state observation; not a retirement authorization or final checkpoint verification.','The lease and service state must continue to be monitored.']}

def observe_original_retired(root,lock):
 root=Path(root).absolute();legacy=root/'experiments/gate_moe_forward'
 if root!=Path.home()/'TradingUni' or Path(lock.path).absolute()!=legacy/'paper_state/writer.lock':raise ValueError('unexpected original workspace or lock')
 return observe_retired('gate-moe-paper.service',legacy,('monitor.py','paper'),lock,require_disabled=True,fragment=Path.home()/'.config/systemd/user/gate-moe-paper.service')
