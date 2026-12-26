"""Connected stage dispatcher. All science is delegated to real stage handlers."""
import json,os,stat,tempfile,time
from datetime import datetime,timezone
from pathlib import Path
import stageplan5b

def _status(root,payload):
 path=root/'phase5b_status.json'
 fd,tmp=tempfile.mkstemp(prefix='.status-',dir=root)
 try:
  with os.fdopen(fd,'w') as f:json.dump(payload,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
  os.replace(tmp,path)
 finally:
  Path(tmp).unlink(missing_ok=True)

def _append(path,payload):
 fd=os.open(path,os.O_WRONLY|os.O_APPEND|os.O_CREAT|os.O_NOFOLLOW,0o600)
 try:
  st=os.fstat(fd)
  if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1:raise ValueError('unsafe stage event log')
  data=(json.dumps(payload,sort_keys=True,allow_nan=False)+'\n').encode();os.write(fd,data);os.fsync(fd)
 finally:os.close(fd)

def make_event(root):
 root=Path(root).resolve()
 def event(step,state):
  row={'utc':datetime.now(timezone.utc).isoformat(),'phase':step.op,'key':step.key.name if step.key else None,'stage':step.name,'state':state,'worker_pid':os.getpid()}
  _status(root,row);_append(root/'logs/stages.jsonl',row)
  print(json.dumps(row,sort_keys=True),flush=True)
 return event

def run(root,context):
 """The provider binds every real stage before anything is dispatched.

 The provider's `check` revalidates scientific dependencies. Exceptions set a
 truthful failure state without overwriting an explicit Git-pending outcome.
 """
 root=Path(root).resolve()
 try:
  import handlers5b
  if not hasattr(handlers5b,'build'):raise RuntimeError('missing connected handler provider')
  handlers,check=handlers5b.build(root,context)
  if set(handlers)!=stageplan5b.OPS or not all(callable(v) for v in handlers.values()) or not callable(check):raise RuntimeError('incomplete registered scientific handler implementation')
  return stageplan5b.execute(handlers=handlers,check=check,guard=context.guard,event=make_event(root))
 except BaseException as exc:
  try:
   path=root/'phase5b_status.json';last=json.loads(path.read_text()) if path.is_file() and not path.is_symlink() else {}
   if last.get('phase')!='SCIENCE_COMPLETE_PUBLICATION_PENDING':
    _status(root,{'utc':datetime.now(timezone.utc).isoformat(),'phase':'FAILED','last_stage':last.get('stage'),'last_stage_state':last.get('state'),'error_type':type(exc).__name__,'error':str(exc)[:1000],'worker_pid':os.getpid()})
  except (OSError,ValueError,TypeError):
   # The original exception remains visible in the supervisor log.
   pass
  raise
