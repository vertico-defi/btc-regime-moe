"""Verify actual dashboard open, close and reopen without controlling workers."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent
sys.path.insert(0,str(HERE));sys.path.append(str(EX/'gate_moe_forward_expanded/src'))
import guard4b
from clock_guard import ClockProbe

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 py=EX/'macrohft_benchmark/.venv311/bin/python'
 if Path(sys.executable).resolve()!=py.resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
 os.umask(0o077);state=json.loads((ROOT/'production/standby_supervisor.json').read_text());folder=Path(state['folder']).absolute()
 if folder.parent!=ROOT/'production' or folder.resolve()!=folder or folder.is_symlink():raise ValueError('unsafe standby folder')
 panel=folder/'panel.json'
 if panel.is_symlink():raise ValueError('unsafe standby panel')
 pid=state['worker_pid'];ticks=state['worker_start_ticks'];probe=ClockProbe(ROOT,EX)
 def healthy():
  sample=probe.read();ident=guard4b.identity(pid)
  if sample['alerts'] or sample['warnings'] or not ident or ident.get('ticks')!=ticks or ident.get('state') not in ('R','S','D','I'):raise ValueError('guard or standby identity changed')
  return json.loads(panel.read_text())
 before=healthy();cmd=[str(py),'-I','-B',str(HERE/'standby_dashboard.py')]
 first=subprocess.run([*cmd,'--follow','--count','2','--interval','1'],cwd=ROOT,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=10)
 second=subprocess.run(cmd,cwd=ROOT,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=10)
 after=healthy();latest=json.loads((ROOT/'production/standby_supervisor.json').read_text())
 if first.returncode or second.returncode or first.stdout.count('DATA-ONLY STANDBY — NO ACCOUNTS ENROLLED')!=2 or second.stdout.count('DATA-ONLY STANDBY — NO ACCOUNTS ENROLLED')!=1:raise ValueError('dashboard open or reopen failed')
 if latest.get('worker_pid')!=pid or latest.get('worker_start_ticks')!=ticks or after['last_slot_ms']<=before['last_slot_ms'] or after['accepted_messages']<=before['accepted_messages'] or after.get('accounts')!=0:raise ValueError('standby did not advance while dashboard opened and closed')
 result={'status':'pass_data_only_standby_dashboard_isolation_only','worker_pid':pid,'worker_start_ticks':ticks,'clock_advanced':True,'feed_count_advanced':True,'dashboard_open_close_reopen':True,'accounts_enrolled':0,'source_sha256':{n:sha(HERE/n) for n in ('standby_dashboard.py','audit_standby_dashboard.py')},'limitations':['Data-only standby verification; not a production five-account dashboard or handover authorization.']}
 dest=ROOT/('STANDBY_DASHBOARD_AUDIT_'+str(time.time_ns())+'.json');fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as stream:json.dump(result,stream,sort_keys=True,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
 print(json.dumps({'receipt':str(dest),'receipt_sha256':sha(dest),**result}),flush=True)
if __name__=='__main__':main()
