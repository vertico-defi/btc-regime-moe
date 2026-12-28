"""Synthetic-only child holding a fixture lock and emitting its own panel."""
import fcntl,json,os,signal,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(folder):
 folder=Path(folder).absolute();base=ROOT/'tmp/synthetic'
 if folder.parent!=base or folder.resolve()!=folder or folder.is_symlink():raise ValueError('synthetic folder required')
 fd=os.open(folder/'writer.lock',os.O_RDONLY|os.O_NOFOLLOW);lock=os.fdopen(fd,'r');stop=[];signal.signal(signal.SIGTERM,lambda *a:stop.append(True))
 try:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);fields=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split();identity={'pid':os.getpid(),'ticks':int(fields[19])}
  path=folder/'holder.json';out=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
  with os.fdopen(out,'w') as stream:json.dump(identity,stream);stream.flush();os.fsync(stream.fileno())
  emitted=False
  while not stop:
   if not emitted and (folder/'emit_panel').is_file():
    panel={'scope':'PAPER ACTIVE','running':True,'writer_pid':os.getpid(),'last_slot_ms':time.time_ns()//1000000};out=os.open(folder/'panel.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(out,'w') as stream:json.dump(panel,stream);stream.flush();os.fsync(stream.fileno())
    emitted=True
   time.sleep(.05)
 finally:lock.close()
if __name__=='__main__':main(sys.argv[1])
