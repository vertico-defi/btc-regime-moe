"""Exercise only a pilot's viewer; never signal or alter its writer."""
import fcntl,hashlib,json,os,pty,select,struct,subprocess,sys,termios,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from dashboard_fixture import open_database

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def alive(pid,ticks):
 try:
  fields=(Path('/proc')/str(pid)/'stat').read_text().rsplit(')',1)[1].split();return int(fields[19])==ticks and fields[0] not in ('Z','X')
 except (OSError,ValueError,IndexError):return False
def latest(folder):
 db=open_database(folder)
 try:return db.execute('SELECT max(t) FROM ticks').fetchone()[0]
 finally:db.close()
def viewer(folder):
 master,slave=pty.openpty();fcntl.ioctl(slave,termios.TIOCSWINSZ,struct.pack('HHHH',24,120,0,0));env={**os.environ,'TERM':'xterm'};p=subprocess.Popen([sys.executable,'-I','-B',str(HERE/'dashboard_tui.py'),str(folder)],stdin=slave,stdout=slave,stderr=slave,env=env);os.close(slave);out=b''
 try:
  deadline=time.monotonic()+8
  while time.monotonic()<deadline and b'PRELIMINARY PILOT VIEWER' not in out:
   ready,_,_=select.select([master],[],[],.5)
   if ready:out+=os.read(master,65536)
   if p.poll() is not None:break
  if b'PRELIMINARY PILOT VIEWER' not in out:raise ValueError('pilot terminal viewer did not render')
  os.write(master,b'q')
  if p.wait(timeout=5)!=0:raise ValueError('pilot viewer did not exit cleanly')
  return p.pid
 finally:
  if p.poll() is None:p.terminate();p.wait(timeout=5)
  os.close(master)

def audit(folder):
 folder=Path(folder).absolute();base=ROOT/'pilot'
 if base not in folder.parents or folder.resolve()!=folder:raise ValueError('only an isolated pilot can be audited')
 events=[json.loads(line) for line in (folder/'process_events.jsonl').read_text().splitlines()];starts=[x for x in events if x.get('event')=='start']
 if not starts:raise ValueError('missing pilot writer identity')
 current=starts[-1];pid=current['pid'];ticks=current['start_ticks']
 if not alive(pid,ticks):raise ValueError('pilot writer is not running')
 before=latest(folder);viewers=[]
 for _ in range(2):
  viewers.append(viewer(folder));deadline=time.monotonic()+8;previous=latest(folder)
  while time.monotonic()<deadline and latest(folder)==previous:time.sleep(.2)
  if not alive(pid,ticks) or latest(folder)==previous:raise ValueError('pilot writer did not continue after viewer exit')
 after=latest(folder)
 if before is None or after is None or after<=before or viewers[0]==viewers[1]:raise ValueError('viewer isolation check incomplete')
 result={'status':'pass_pilot_dashboard_isolation_only','writer_pid':pid,'writer_start_ticks':ticks,'viewer_pids':viewers,'before_slot_ms':before,'after_slot_ms':after,'plan_sha256':sha(folder/'plan.json'),'viewer_sha256':sha(HERE/'dashboard_tui.py'),'limitations':['The writer identity and advancing local pilot clock were checked; full pilot and production acceptance require separate checks.']};out=folder/'DASHBOARD_ISOLATION.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 return result
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('usage: audit_pilot_dashboard.py PILOT_DIRECTORY')
 print(json.dumps(audit(sys.argv[1]),sort_keys=True),flush=True)
