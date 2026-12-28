"""Exercise SIGTERM-only behavior on a uniquely named disposable user unit.

Never accepts a caller-selected unit or touches a live service. This does not
establish a production stop, reboot behavior or publisher in-flight safety.
"""
import json,os,re,subprocess,sys,time,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'));sys.path.append(str(ROOT.parent/'gate_moe_forward_expanded/src'))
from clock_guard import ClockProbe
from five_pilot_plan import evaluate
import guard4b

def command(args,timeout=10):
 p=subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=timeout)
 if p.returncode:raise RuntimeError('fixture command failed: '+p.stderr[-500:])
 return p.stdout

def observe(unit,description,*,allow_unloaded=False):
 if not re.fullmatch(r'gate-five-term-fixture-[0-9a-f]{32}\.service',unit):raise ValueError('invalid fixture unit')
 text=command(['systemctl','--user','show',unit,'-p','Id','-p','Description','-p','Transient','-p','LoadState','-p','ActiveState','-p','SubState','-p','MainPID','-p','ExecMainCode','-p','ExecMainStatus','-p','NRestarts'])
 out=dict(line.split('=',1) for line in text.splitlines() if '=' in line)
 if allow_unloaded and out.get('Id')==unit and out.get('LoadState')=='not-found':return out
 if out.get('Id')!=unit or out.get('Description')!=description or out.get('Transient')!='yes':raise ValueError('fixture service identity differs')
 return out

def run():
 if Path(sys.executable).resolve()!=(ROOT.parent/'macrohft_benchmark/.venv311/bin/python').resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
 probe=ClockProbe(ROOT,ROOT.parent);sample=probe.read();budget=evaluate()
 if sample.get('alerts') or sample.get('warnings') or budget.get('status')!='pilot_preflight_pass_pending_independent_review' or not all(budget.get('checks',{}).values()):raise ValueError('live resource guard is not healthy')
 token=uuid.uuid4().hex;unit='gate-five-term-fixture-'+token+'.service';description='Gate five disposable SIGTERM fixture '+token;created=False
 try:
  command(['systemd-run','--user','--quiet','--unit',unit,'--description',description,'--property=Restart=on-failure','--property=RestartSec=1s','--property=Nice=15','--property=IOSchedulingClass=idle','--property=MemoryMax=64M','--property=RuntimeMaxSec=25','/usr/bin/node','-e','setInterval(()=>{},1000)'],timeout=15);created=True
  initial=observe(unit,description)
  if initial.get('ActiveState')!='active' or int(initial.get('MainPID','0'))<=0:raise ValueError('fixture did not start')
  pid=int(initial['MainPID']);identity=guard4b.identity(pid)
  if not identity:raise ValueError('fixture process identity unavailable')
  started=time.monotonic();command(['systemctl','--user','kill','--kill-whom=all','--signal=SIGTERM',unit]);terminal=None
  while time.monotonic()-started<10:
   x=observe(unit,description,allow_unloaded=True);current=guard4b.identity(pid)
   if (x.get('LoadState')=='not-found' or x.get('ActiveState') in ('inactive','failed') and x.get('MainPID')=='0') and (not current or current.get('ticks')!=identity['ticks'] or current.get('state') in ('Z','X')):terminal=x;break
   time.sleep(.1)
  if terminal is None:raise ValueError('fixture did not exit after SIGTERM')
  time.sleep(2);again=observe(unit,description,allow_unloaded=True);current=guard4b.identity(pid)
  if not (again.get('LoadState')=='not-found' or again.get('MainPID')=='0' and again.get('ActiveState') in ('inactive','failed')) or (current and current.get('ticks')==identity['ticks'] and current.get('state') not in ('Z','X')):raise ValueError('fixture process still active or restarted')
  return {'status':'synthetic_signal_only_fixture_passed','elapsed_seconds':round(time.monotonic()-started,3),'terminal_load_state':terminal.get('LoadState'),'terminal_state':terminal.get('ActiveState'),'exit_code':terminal.get('ExecMainCode'),'exit_status':terminal.get('ExecMainStatus'),'restart_observation':'no running fixture observed over two seconds','limitations':['Disposable Node fixture only, not either real service.','A transient unit may unload, so its systemd restart counter may be unavailable.','No in-flight publisher state, reboot persistence or live retirement was tested.','The proposed production adapter and authorization remain unverified.']}
 finally:
  if created:
   try:
    x=observe(unit,description,allow_unloaded=True)
    if int(x.get('MainPID','0'))>0:command(['systemctl','--user','kill','--kill-whom=all','--signal=SIGTERM',unit])
   except (OSError,ValueError,RuntimeError,subprocess.SubprocessError):pass
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
