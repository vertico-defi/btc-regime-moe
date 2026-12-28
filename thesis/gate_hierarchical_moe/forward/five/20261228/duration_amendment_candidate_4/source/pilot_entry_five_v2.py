"""Bounded public-feed pilot only; deliberately cannot start production."""
import argparse,asyncio,fcntl,hashlib,json,os,signal,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));sys.path.append(str(EX/'gate_moe_forward_expanded/src'))
import guard4b
from clock_guard import ClockProbe
from cohort_loop import run_cohorts
from five_pilot_plan import evaluate
from five_models import load,ROSTER
PY=EX/'macrohft_benchmark/.venv311/bin/python'
SOURCES=('pilot_entry_five.py','pilot_supervisor_five.py','seal_pilot_plan.py','verify_pilot_plan.py','five_pilot_plan.py','storage_allowance.py','clock_guard.py','trusted_vendor.py','five_models.py','independent_oracle.py','assess_pilot_five.py','five_views.py','five_cli.py','audit_pilot_dashboard.py','cohort_loop.py','pilot_cohort_journal.py','cohort_engine.py','cohort_journal.py','journal.py','account.py','pilot_loop.py','storage_monitor.py')
RECEIPTS=('sample_parity_receipt.json','edge_parity_receipt.json','hmm_evidence_receipt.json','five_stress_receipt.json','five_realtime_receipt.json','source_tests_v2_receipt.json','pilot_entry_tests_v9_receipt.json','targeted_cases_receipt.json','storage_baseline_receipt.json','storage_baseline_audit.json','vendor_binding.json')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write_new(path,value):
 fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(value,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def safe_folder(text):
 folder=Path(text).absolute()
 if folder.parent!=ROOT/'pilot' or folder.resolve()!=folder or folder.is_symlink():raise ValueError('pilot folder outside isolated workspace')
 return folder
def check_plan(folder):
 folder=safe_folder(folder);path=folder/'plan.json'
 if path.is_symlink() or not path.is_file():raise ValueError('missing sealed pilot plan')
 plan=json.loads(path.read_text());current=evaluate()
 if current['status']!='pilot_preflight_pass_pending_independent_review':raise ValueError('pilot preflight failed: '+json.dumps(current['reasons'],sort_keys=True))
 if plan.get('status')!='independently_verified_isolated_pilot_plan' or plan.get('roster')!=list(ROSTER) or plan.get('source_sha256')!={n:sha(HERE/n) for n in SOURCES}:raise ValueError('pilot plan or source binding mismatch')
 if plan.get('receipt_sha256')!={n:sha(ROOT/n) for n in RECEIPTS}:raise ValueError('pilot verification evidence changed')
 if plan.get('protocol_sha256')!=sha(ROOT/'PROTOCOL.md') or plan.get('source_test_receipt_sha256')!=sha(ROOT/'source_tests_v2_receipt.json') or plan.get('baseline_receipt_sha256')!=sha(ROOT/'storage_baseline_receipt.json'):raise ValueError('pilot evidence binding mismatch')
 if type(plan.get('drain_bytes')) is not int or plan['drain_bytes']<current['drain_bytes']+current['synthetic_own_operating_allowance_bytes']+current['unexplained_24h_allowance_bytes']+current['legacy_24h_allowance_bytes']:raise ValueError('pilot disk allowance changed')
 return plan
class StrictProbe(ClockProbe):
 def read(self):
  result=super().read();result['alerts'].extend('telemetry_gap_'+x for x in result.get('warnings',[]));return result
async def execute(folder):
 plan=check_plan(folder);__import__("duration_amendment").verify(folder)
 from trusted_vendor import ensure
 ensure()
 from websockets.asyncio.client import connect
 probe=StrictProbe(ROOT,EX);sample=probe.read()
 if sample['alerts'] or sample['warnings']:raise ValueError('prelaunch operational guard unhealthy')
 models=load();mean,std=models.reference.head[42][:2];signature={'schema':'five_isolated_pilot_v1','roster':list(ROSTER),'plan_sha256':sha(folder/'plan.json')};initial={'cohort_id':'five','roster':list(ROSTER),'recipe_sha256':sha(HERE/'five_models.py'),'verification_sha256':sha(folder/'plan.json'),'initial_wealth':10000};stop=asyncio.Event();loop=asyncio.get_running_loop()
 for sig in (signal.SIGINT,signal.SIGTERM):loop.add_signal_handler(sig,stop.set)
 print(json.dumps({'stage':'isolated_five_pilot_running','pid':os.getpid(),'folder':str(folder),'production':False}),flush=True)
 result=await run_cohorts(folder,signature,'pilot',initial,models,mean,std,probe,connect,stop,max_seconds=7200,drain_bytes=plan['drain_bytes']);result.update(scope='isolated_five_pilot_only',plan_sha256=sha(folder/'plan.json'),pid=os.getpid());write_new(folder/('session_'+str(time.time_ns())+'.json'),result);print(json.dumps({'stage':'isolated_five_pilot_stopped','status':result['status'],'decisions':result['decisions'],'missed':result['missed'],'accepted_messages':result['feed']['accepted']}),flush=True)
 if result['status']!='pilot_drained' or result['faulted']:raise RuntimeError('pilot did not drain normally')
def main():
 if Path(sys.executable).resolve()!=PY.resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
 os.umask(0o077);parser=argparse.ArgumentParser();parser.add_argument('command',choices=('check','run'));parser.add_argument('--folder');args=parser.parse_args()
 if args.command=='check':print(json.dumps(evaluate(),sort_keys=True));return
 if not args.folder:raise ValueError('a sealed pilot directory is required')
 folder=safe_folder(args.folder);fd=os.open(folder/'launch.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'a+') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);asyncio.run(execute(folder))
if __name__=='__main__':main()
