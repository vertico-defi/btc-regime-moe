"""Read-only terminal status for the existing data-only standby, never trading."""
import argparse,json,os,sys,time
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent
sys.path.append(str(EX/'gate_moe_forward_expanded/src'))
import guard4b

def render(state,panel,identity,now_ms):
 pid=state.get('worker_pid');last=panel.get('last_slot_ms');risk=panel.get('risk')
 if state.get('status')!='data_only_standby_running' or type(pid) is not int or not isinstance(identity,dict) or identity.get('pid')!=pid or identity.get('ticks')!=state.get('worker_start_ticks') or identity.get('state') not in ('R','S','D','I'):raise ValueError('standby worker identity is not current')
 if panel.get('scope')!='DATA-ONLY STANDBY' or panel.get('running') is not True or panel.get('writer_pid')!=pid or type(panel.get('accounts')) is not int or panel['accounts']!=0 or type(last) is not int or not 0<=now_ms-last<=3000:raise ValueError('standby panel is stale or inconsistent')
 if not isinstance(risk,dict) or not isinstance(risk.get('alerts'),list) or type(panel.get('ready')) is not bool:raise ValueError('standby health is invalid')
 for key in ('accepted_messages','reconnects','missed'):
  if type(panel.get(key)) is not int or panel[key]<0:raise ValueError('standby counter invalid')
 utc=datetime.fromtimestamp(last/1000,timezone.utc).isoformat()
 return ('DATA-ONLY STANDBY — NO ACCOUNTS ENROLLED\n'
         f"UTC {utc} | worker {pid} | warm {'ready' if panel['ready'] else 'in progress'} | "
         f"feed messages {panel['accepted_messages']} | reconnects {panel['reconnects']} | "
         f"missing slots {panel['missed']} | alerts {', '.join(map(str,risk['alerts'])) or 'none'}")

def snapshot():
 state=json.loads((ROOT/'production/standby_supervisor.json').read_text());folder=Path(state['folder']).absolute()
 if folder.parent!=ROOT/'production' or folder.resolve()!=folder or folder.is_symlink():raise ValueError('unsafe standby folder')
 fd=os.open(folder/'panel.json',os.O_RDONLY|os.O_NOFOLLOW)
 with os.fdopen(fd,'r') as stream:panel=json.load(stream)
 return render(state,panel,guard4b.identity(state.get('worker_pid')),time.time_ns()//1000000)

def main():
 py=EX/'macrohft_benchmark/.venv311/bin/python'
 if Path(sys.executable).resolve()!=py.resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--follow',action='store_true');parser.add_argument('--count',type=int);parser.add_argument('--interval',type=float,default=2);args=parser.parse_args()
 if args.count is not None and (args.count<1 or args.count>3600):raise ValueError('invalid display count')
 if not .5<=args.interval<=60:raise ValueError('invalid refresh interval')
 count=0
 while True:
  print(snapshot(),flush=True);count+=1
  if not args.follow or (args.count is not None and count>=args.count):break
  time.sleep(args.interval)

if __name__=='__main__':
 try:main()
 except (OSError,ValueError,KeyError,TypeError) as exc:raise SystemExit('STANDBY_VIEW_UNAVAILABLE: '+str(exc))
