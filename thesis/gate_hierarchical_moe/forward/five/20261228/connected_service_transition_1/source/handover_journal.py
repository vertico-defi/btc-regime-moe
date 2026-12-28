"""Durable intent log for candidate handover rules; performs no live actions."""
import fcntl,hashlib,json,os,time
from pathlib import Path
from handover_decision import decide
ROOT=Path(__file__).resolve().parents[1]
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
class HandoverJournal:
 def __init__(self,folder,scope):
  folder=Path(folder).absolute();base=ROOT/'tmp/synthetic' if scope=='synthetic' else ROOT/'production' if scope=='production' else None
  if base is None or folder.parent!=base or folder.resolve()!=folder or folder.is_symlink():raise ValueError('unsafe handover scope')
  os.umask(0o077);folder.mkdir(mode=0o700,parents=True,exist_ok=True)
  if folder.stat().st_uid!=os.getuid() or folder.stat().st_mode&0o077:raise ValueError('unsafe handover folder')
  self.folder=folder;fd=os.open(folder/'handover.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600);self.lock=os.fdopen(fd,'a+')
  try:
   fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB);self.state='waiting';self.digest='0'*64;self.sequence=0;self.path=folder/'handover.jsonl'
   if self.path.is_symlink():raise ValueError('unsafe handover journal')
   if self.path.exists():
    with self.path.open('rb') as f:
     for line in f:
      if not line.endswith(b'\n'):raise ValueError('incomplete handover journal')
      row=json.loads(line);digest=row.pop('digest',None)
      if row.get('sequence')!=self.sequence+1 or row.get('previous_sha256')!=self.digest or row.get('before')!=self.state or digest!=hashlib.sha256(canonical(row)).hexdigest():raise ValueError('handover journal integrity error')
      expected=decide(self.state,row['facts'])
      if row.get('after')!=expected['state'] or row.get('action')!=expected['action']:raise ValueError('handover decision mismatch')
      self.state=row['after'];self.digest=digest;self.sequence+=1
  except BaseException:self.lock.close();raise
 def append(self,facts):
  result=decide(self.state,facts);row={'sequence':self.sequence+1,'previous_sha256':self.digest,'before':self.state,'after':result['state'],'action':result['action'],'facts':facts,'utc_ns':time.time_ns()};digest=hashlib.sha256(canonical(row)).hexdigest();row['digest']=digest;fd=os.open(self.path,os.O_CREAT|os.O_APPEND|os.O_WRONLY|os.O_NOFOLLOW,0o600)
  with os.fdopen(fd,'ab') as f:f.write(canonical(row)+b'\n');f.flush();os.fsync(f.fileno())
  self.state=result['state'];self.sequence+=1;self.digest=digest;return result
 def close(self):self.lock.close()
