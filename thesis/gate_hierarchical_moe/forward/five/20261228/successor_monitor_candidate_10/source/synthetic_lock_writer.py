"""Synthetic systemd writer used only for cooperative lock race tests."""
import fcntl,json,os,signal,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(folder):
 folder=Path(folder).absolute();base=ROOT/'tmp/synthetic'
 if folder.parent!=base or folder.resolve()!=folder or folder.is_symlink():raise ValueError('synthetic folder required')
 fd=os.open(folder/'writer.lock',os.O_RDONLY|os.O_NOFOLLOW);f=os.fdopen(fd,'r');event=folder/'writer_events.jsonl'
 def emit(status):
  out=os.open(event,os.O_CREAT|os.O_APPEND|os.O_WRONLY|os.O_NOFOLLOW,0o600)
  with os.fdopen(out,'a') as stream:stream.write(json.dumps({'pid':os.getpid(),'status':status})+'\n');stream.flush();os.fsync(stream.fileno())
 try:
  try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:emit('blocked');return 3
  emit('acquired');stopped=[];signal.signal(signal.SIGTERM,lambda *args:stopped.append(True))
  while not stopped:time.sleep(.1)
  emit('stopped');return 0
 finally:f.close()
if __name__=='__main__':raise SystemExit(main(sys.argv[1]))
