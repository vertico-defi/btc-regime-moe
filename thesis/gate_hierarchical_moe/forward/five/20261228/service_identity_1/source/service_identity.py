"""Read-only systemd, process-birth and writer-lock identity observation.

No method controls a service or acquires its lock. An observation does not
authorize retirement, establish a safe account boundary or resolve dependants.
"""
import os,stat,subprocess
from pathlib import Path

PROPERTIES=('Id','LoadState','ActiveState','SubState','MainPID','ControlGroup','FragmentPath','ExecMainStartTimestampMonotonic')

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
