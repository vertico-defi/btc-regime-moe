"""Read-only successor process and panel heartbeat validation."""
import json,os,stat,time
from pathlib import Path
def check(panel_path,expected_pid,expected_ticks,identity,*,now=None):
 now=time.time() if now is None else now
 if type(expected_pid) is not int or expected_pid<=0 or type(expected_ticks) is not int or expected_ticks<0:raise ValueError('invalid expected worker identity')
 info=identity(expected_pid)
 if not isinstance(info,dict) or info.get('pid')!=expected_pid or info.get('ticks')!=expected_ticks or info.get('state') not in ('R','S','D','I'):return False
 path=Path(panel_path)
 try:
  st=path.stat(follow_symlinks=False)
  if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or not 0<=now-st.st_mtime<=3:return False
  fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
  with os.fdopen(fd,'r') as stream:
   current=os.fstat(stream.fileno())
   if (current.st_dev,current.st_ino)!=(st.st_dev,st.st_ino):return False
   panel=json.load(stream)
  last=panel.get('last_slot_ms')
  return panel.get('scope')=='PAPER ACTIVE' and panel.get('running') is True and panel.get('writer_pid')==expected_pid and type(last) is int and 0<=now*1000-last<=3000
 except (OSError,ValueError,TypeError,KeyError,json.JSONDecodeError):return False
