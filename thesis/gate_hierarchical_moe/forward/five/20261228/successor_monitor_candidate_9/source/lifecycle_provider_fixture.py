"""Authenticated synthetic lifecycle provider; never accesses a live service."""
import hashlib,json,os,time
from pathlib import Path
from successor_heartbeat import check as heartbeat
from ownership_lock_fixture import ROOT
class SyntheticLifecycle:
 scope='synthetic_fixture_only'
 def __init__(self,folder,lock,receipt_sha256,identity,*,panel_path=None,bootstrap_seconds=8):
  folder=Path(folder).absolute();base=ROOT/'tmp/synthetic'
  if folder.parent!=base or folder.resolve()!=folder or folder.is_symlink() or lock.path!=folder/'writer.lock':raise ValueError('synthetic lifecycle folder and lock required')
  if type(receipt_sha256) is not str or len(receipt_sha256)!=64 or type(bootstrap_seconds) not in (int,float) or not 0<bootstrap_seconds<=8:raise ValueError('invalid synthetic lifecycle binding')
  panel=folder/'panel.json' if panel_path is None else Path(panel_path).absolute()
  if folder not in panel.parents or panel.resolve()!=panel or panel.is_symlink():raise ValueError('unsafe synthetic successor panel')
  self.folder=folder;self.panel=panel;self.lock=lock;self.expected=receipt_sha256;self.identity=identity;self.pid=os.getpid();info=identity(self.pid)
  if not isinstance(info,dict) or info.get('pid')!=self.pid or type(info.get('ticks')) is not int:raise ValueError('worker identity unavailable')
  self.ticks=info['ticks'];self.started=time.monotonic();self.bootstrap_seconds=float(bootstrap_seconds);self.seen=False
  if not self.assert_owner():raise ValueError('synthetic retirement or ownership unverified')
 def assert_owner(self):
  try:
   p=self.folder/'retirement.json'
   lock_check=getattr(self.lock,'assert_owner',None) or getattr(self.lock,'intact',None)
   if not callable(lock_check) or p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=self.expected or not lock_check():return False
   doc=json.loads(p.read_text());info=self.identity(self.pid)
   if doc!={'scope':'synthetic_only','status':'retirement_verified','lock_device':self.lock.identity[0],'lock_inode':self.lock.identity[1]} or not isinstance(info,dict) or info.get('pid')!=self.pid or info.get('ticks')!=self.ticks or info.get('state') not in ('R','S','D','I'):return False
   if callable(getattr(self.lock,'assert_owner',None)):return True
   dev,ino=self.lock.identity
   for line in Path('/proc/locks').read_text().splitlines():
    fields=line.split()
    if len(fields)<8 or fields[1:4]!=['FLOCK','ADVISORY','WRITE'] or fields[4]!=str(self.pid):continue
    major,minor,inode=fields[5].split(':')
    if int(major,16)==os.major(dev) and int(minor,16)==os.minor(dev) and int(inode)==ino:return True
   return False
  except (OSError,ValueError,TypeError,KeyError):return False
 def observe(self,sample):
  owned=self.assert_owner();panel=self.panel;fresh=heartbeat(panel,self.pid,self.ticks,self.identity)
  if fresh:self.seen=True
  boot=owned and not self.seen and not panel.exists() and not panel.is_symlink() and 0<=time.monotonic()-self.started<=self.bootstrap_seconds
  return {'phase':'bootstrapping' if boot else 'after_retirement','retirement_verified':owned,'ownership_verified':owned,'successor_heartbeat_fresh':fresh}
