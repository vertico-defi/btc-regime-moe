"""Fail-closed Linux flock verification through the held descriptor's fdinfo.

This verifies an already-held advisory lock; it never acquires or changes one.
The caller remains responsible for authenticating the service and its lifecycle.
"""
import os,stat
from pathlib import Path

def held(path,file,identity,pid):
 try:
  if type(pid) is not int or pid!=os.getpid() or not isinstance(identity,tuple) or len(identity)!=2:return False
  dev,ino=identity
  if type(dev) is not int or type(ino) is not int:return False
  fd=file.fileno();current=Path(path).stat(follow_symlinks=False);opened=os.fstat(fd)
  if not stat.S_ISREG(current.st_mode) or not stat.S_ISREG(opened.st_mode) or current.st_uid!=os.getuid() or opened.st_uid!=os.getuid() or current.st_nlink!=1 or opened.st_nlink!=1:return False
  if (current.st_dev,current.st_ino)!=(dev,ino) or (opened.st_dev,opened.st_ino)!=(dev,ino):return False
  text=Path('/proc/self/fdinfo').joinpath(str(fd)).read_text()
  matches=[]
  for line in text.splitlines():
   fields=line.split()
   if not fields or fields[0]!='lock:':continue
   if len(fields)!=9 or fields[2:5]!=['FLOCK','ADVISORY','WRITE'] or fields[5]!=str(pid) or fields[7:]!=['0','EOF']:continue
   major,minor,inode=fields[6].split(':')
   matches.append((int(major,16),int(minor,16),int(inode)))
  return matches==[(os.major(dev),os.minor(dev),ino)]
 except (OSError,ValueError,TypeError,AttributeError):return False
