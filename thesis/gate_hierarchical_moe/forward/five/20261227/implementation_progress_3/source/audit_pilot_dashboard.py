"""Open and close the real pilot viewer while verifying its writer advances."""
import json,os,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
def panel(folder):
 path=folder/'panel.json'
 if path.is_symlink() or not path.is_file():raise ValueError('pilot panel unavailable')
 return json.loads(path.read_text())
def main():
 if len(sys.argv) not in (2,3) or (len(sys.argv)==3 and sys.argv[2]!='--synthetic'):raise ValueError('pilot folder required')
 synthetic=len(sys.argv)==3;folder=Path(sys.argv[1]).absolute();base=ROOT/'tmp/synthetic' if synthetic else ROOT/'pilot'
 if folder.parent!=base or folder.resolve()!=folder or folder.is_symlink():raise ValueError('invalid pilot folder')
 before=panel(folder);pid=before.get('writer_pid')
 if not before.get('running') or type(pid) is not int or not (Path('/proc')/str(pid)).is_dir():raise ValueError('pilot writer not confirmed')
 cmd=[sys.executable,'-I','-B',str(HERE/'five_cli.py'),'--folder',str(folder),'view'];one=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
 if one.returncode or any(k not in one.stdout for k in ('VOL','NET','FIX','GATE','REG')):raise ValueError('five-row dashboard failed')
 viewer=subprocess.Popen([*cmd,'--follow'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
 try:
  time.sleep(3)
  if viewer.poll() is not None:raise ValueError('detachable dashboard did not stay open')
 finally:
  if viewer.poll() is None:viewer.terminate();viewer.wait(timeout=5)
 after=panel(folder)
 if not after.get('running') or after.get('writer_pid')!=pid or not (Path('/proc')/str(pid)).is_dir() or after.get('last_slot_ms',0)<=before.get('last_slot_ms',0) or after.get('accepted_messages',0)<=before.get('accepted_messages',0):raise ValueError('pilot worker or public feed did not advance while dashboard detached')
 result={'status':'pass_synthetic_dashboard_isolation_only' if synthetic else 'pass_pilot_dashboard_isolation_only','writer_pid':pid,'before_slot_ms':before['last_slot_ms'],'after_slot_ms':after['last_slot_ms'],'accepted_messages_before':before['accepted_messages'],'accepted_messages_after':after['accepted_messages'],'limitations':['Viewer isolation only; production service and reboot persistence remain unverified.']}
 dest=folder/('SYNTHETIC_DASHBOARD_ISOLATION.json' if synthetic else 'DASHBOARD_ISOLATION.json')
 with dest.open('x') as f:json.dump(result,f,indent=2)
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
