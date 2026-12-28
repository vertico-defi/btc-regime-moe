"""Read-only retry viewer detachment check; never controls the pilot worker."""
import hashlib,json,os,re,subprocess,sys,time,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
import guard4b
ROSTER={'VOL','NET','FIX','GATE','REG'}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def view_rows(text):
 rows=[x.split()[0] for x in text.splitlines() if x.split() and x.split()[0] in ROSTER]
 if len(rows)!=5 or set(rows)!=ROSTER:raise ValueError('dashboard does not show exactly five policies')
 return rows
def main(folder):
 folder=Path(folder).absolute();base=ROOT/'pilot';state=json.loads((base/'supervisor.json').read_text());panel=folder/'panel.json'
 if folder.parent!=base or folder.resolve()!=folder or folder.is_symlink() or panel.is_symlink() or Path(state.get('folder',''))!=folder or state.get('status')!='isolated_pilot_running':raise ValueError('running isolated pilot identity not confirmed')
 before=json.loads(panel.read_text());pid=state.get('worker_pid');ident=guard4b.identity(pid)
 if type(pid) is not int or not ident or ident.get('ticks')!=state.get('worker_start_ticks') or ident.get('state') in ('Z','X','T','t') or before.get('writer_pid')!=pid or before.get('running') is not True:raise ValueError('pilot writer identity unavailable')
 cmd=[sys.executable,'-I','-B',str(HERE/'five_cli.py'),'--folder',str(folder),'view']
 def single():
  p=subprocess.run(cmd,capture_output=True,text=True,timeout=10,stdin=subprocess.DEVNULL)
  if p.returncode:raise ValueError('dashboard exited unsuccessfully')
  view_rows(p.stdout)
 single();viewer=subprocess.Popen([*cmd,'--follow'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,stdin=subprocess.DEVNULL,start_new_session=True)
 try:
  time.sleep(3)
  if viewer.poll() is not None:raise ValueError('dashboard did not remain open')
 finally:
  if viewer.poll() is None:viewer.terminate();viewer.wait(timeout=5)
 single();after=json.loads(panel.read_text());current=guard4b.identity(pid)
 if not current or current.get('ticks')!=ident['ticks'] or after.get('writer_pid')!=pid or after.get('running') is not True or after.get('last_slot_ms',0)<=before.get('last_slot_ms',0) or after.get('accepted_messages',0)<=before.get('accepted_messages',0):raise ValueError('pilot clock or public feed did not advance')
 out={'status':'pass_retry_dashboard_reopen_only','writer_pid':pid,'writer_start_ticks':ident['ticks'],'policy_count':5,'clock_advanced':True,'public_messages_advanced':True,'viewer_open_closed_reopened':True,'source_sha256':{n:sha(HERE/n) for n in ('five_cli.py','five_views.py','audit_retry_dashboard_reopen.py')},'utc_ns':time.time_ns(),'limitations':['Does not independently verify account accounting or production service persistence.','No dashboard output or individual account records are exported.']}
 dest=ROOT/('DASHBOARD_RETRY_VERIFICATION_'+uuid.uuid4().hex+'.json');fd=os.open(dest,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(out,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':out['status'],'writer_pid':pid,'policy_count':5,'receipt':str(dest),'receipt_sha256':sha(dest)}))
if __name__=='__main__':main(sys.argv[1])
