"""Verified data-only standby entry; never arms accounts or retires services."""
import argparse,asyncio,hashlib,json,os,signal,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));sys.path.append(str(EX/'gate_moe_forward_expanded/src'))
import standby_readiness
from clock_guard import ClockProbe
from five_pilot_plan import evaluate
from five_models import load,ROSTER
from standby_worker import run_standby
PY=EX/'macrohft_benchmark/.venv311/bin/python'
SOURCES=('standby_entry.py','standby_supervisor.py','standby_readiness.py','standby_worker.py','standby_recorder.py','standby_clock.py','production_journal.py','production_cohort_journal.py','production_recovery.py','production_views.py','production_cli.py','cohort_engine.py','cohort_journal.py','journal.py','account.py','pilot_loop.py','storage_monitor.py','clock_guard.py','trusted_vendor.py','five_models.py')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def check_plan(folder):
 folder=Path(folder).absolute();base=ROOT/'production'
 if folder.parent!=base or folder.resolve()!=folder or folder.is_symlink():raise ValueError('unsafe standby folder')
 path=folder/'standby_plan.json'
 if path.is_symlink() or not path.is_file():raise ValueError('standby plan missing')
 plan=json.loads(path.read_text());ready=standby_readiness.inspect();current=evaluate()
 if ready['status']!='standby_prerequisites_pass_only' or current['status']!='pilot_preflight_pass_pending_independent_review':raise ValueError('standby prerequisites failed: '+json.dumps(ready['reasons'],sort_keys=True))
 if plan.get('status')!='data_only_standby_plan' or plan.get('roster')!=list(ROSTER) or plan.get('source_sha256')!={n:sha(HERE/n) for n in SOURCES}:raise ValueError('standby source binding mismatch')
 state=json.loads((ROOT/'pilot/supervisor.json').read_text());pilot=Path(state['folder']).absolute();receipt=pilot/'PILOT_RECOVERY_INDEPENDENT.json'
 if pilot.parent!=ROOT/'pilot' or pilot.resolve()!=pilot or pilot.is_symlink() or receipt.is_symlink():raise ValueError('unsafe pilot evidence path')
 if plan.get('pilot_receipt_sha256')!=sha(receipt) or plan.get('pilot_folder')!=str(pilot):raise ValueError('pilot evidence binding mismatch')
 required=current['drain_bytes']+current['synthetic_own_operating_allowance_bytes']+current['unexplained_24h_allowance_bytes']+current['legacy_24h_allowance_bytes']
 if type(plan.get('drain_bytes')) is not int or plan['drain_bytes']<required:raise ValueError('standby operating allowance changed')
 return plan
class StrictProbe(ClockProbe):
 def read(self):
  result=super().read();result['alerts'].extend('telemetry_gap_'+x for x in result.get('warnings',[]));return result
async def execute(folder):
 plan=check_plan(folder);probe=StrictProbe(ROOT,EX)
 for _ in range(3):
  sample=probe.read()
  if sample['alerts'] or sample['warnings']:raise ValueError('standby guard unhealthy')
  await asyncio.sleep(2)
 from trusted_vendor import ensure
 ensure()
 from websockets.asyncio.client import connect
 models=load();mean,std=models.reference.head[42][:2];signature={'schema':'five_production_v1','roster':list(ROSTER),'plan_sha256':sha(folder/'standby_plan.json')};stop=asyncio.Event();loop=asyncio.get_running_loop()
 for sig in (signal.SIGINT,signal.SIGTERM):loop.add_signal_handler(sig,stop.set)
 print(json.dumps({'stage':'data_only_standby_running','pid':os.getpid(),'accounts':0}),flush=True)
 result=await run_standby(folder,signature,models,mean,std,probe,connect,stop,plan['drain_bytes']);print(json.dumps(result),flush=True)
 if result['status']!='standby_stopped':raise RuntimeError('standby stopped under guard; review required')
def main():
 if Path(sys.executable).resolve()!=PY.resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
 os.umask(0o077);p=argparse.ArgumentParser(description=__doc__);p.add_argument('--folder',required=True);args=p.parse_args();asyncio.run(execute(Path(args.folder).absolute()))
if __name__=='__main__':main()
