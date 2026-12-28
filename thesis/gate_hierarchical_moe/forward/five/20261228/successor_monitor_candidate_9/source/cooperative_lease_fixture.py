"""Synthetic stop-to-lock race arbitration; never acquires the live lock."""
import fcntl,os,stat
from pathlib import Path
from ownership_lock_fixture import ROOT
class Lease:
 def __init__(self,path,verify_retirement,service):
  p=Path(path).absolute();base=ROOT/'tmp/synthetic'
  if base not in p.parents or p.resolve()!=p or p.is_symlink() or p.name!='writer.lock':raise ValueError('synthetic lock required')
  def inactive():
   s=service();return isinstance(s,dict) and s.get('service_state')=='inactive' and s.get('monitor_count')==0
  if verify_retirement() is not True or not inactive():raise ValueError('synthetic retirement or inactive service not verified')
  fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW);self.file=os.fdopen(fd,'r');self.path=p;self.pid=os.getpid()
  try:
   st=os.fstat(fd)
   if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1:raise ValueError('unsafe synthetic lock identity')
   fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);self.identity=(st.st_dev,st.st_ino)
   if not self.assert_owner() or verify_retirement() is not True or not inactive():raise ValueError('synthetic retirement changed during lock acquisition')
  except BaseException:self.file.close();raise
 def assert_owner(self):
  try:
   if os.getpid()!=self.pid:return False
   st=self.path.stat(follow_symlinks=False);held=os.fstat(self.file.fileno());dev,ino=self.identity
   if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or (st.st_dev,st.st_ino)!=(dev,ino) or (held.st_dev,held.st_ino)!=(dev,ino):return False
   for line in Path('/proc/locks').read_text().splitlines():
    fields=line.split()
    if len(fields)<8 or fields[1:4]!=['FLOCK','ADVISORY','WRITE'] or fields[4]!=str(self.pid):continue
    major,minor,inode=fields[5].split(':')
    if int(major,16)==os.major(dev) and int(minor,16)==os.minor(dev) and int(inode)==ino:return True
   return False
  except (OSError,ValueError,TypeError):return False
 def close(self):self.file.close()
