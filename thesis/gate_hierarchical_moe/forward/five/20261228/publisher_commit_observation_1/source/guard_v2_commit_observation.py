"""Guard one offline synthetic Rust fixture test; never accesses a chain."""
import hashlib,json,os,shutil,subprocess,sys,time,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;PROJECT=ROOT/'publisher_v2_program_candidate'
sys.path.insert(0,str(HERE));sys.path.insert(0,str(EX/'gate_moe_forward_expanded/src'))
import guard4b as g
from clock_guard import ClockProbe
from five_pilot_plan import evaluate
from handover_preflight import standby_ok

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 py=EX/'macrohft_benchmark/.venv311/bin/python'
 if Path(sys.executable).resolve()!=py.resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
 os.umask(0o077);report=evaluate();gib=1024**3
 if report['status']!='pilot_preflight_pass_pending_independent_review' or report['free_bytes']<report['required_free_bytes']+int(1.5*gib):raise ValueError('insufficient verified capacity for bounded build')
 required=report['required_free_bytes'];g._prepare(ROOT);run=PROJECT/('commit_observation_build_'+uuid.uuid4().hex);run.mkdir(mode=0o700)
 paths={n:PROJECT/n for n in ('Cargo.toml','Cargo.lock','src/lib.rs','tests/commit_observation.rs')};before={n:sha(p) for n,p in paths.items()}
 class Probe(ClockProbe):
  def __init__(self,*args):super().__init__(*args);self.previous=None
  def read(self):
   value=super().read();value['alerts'].extend('unavailable_'+x for x in value.get('warnings',[]))
   if shutil.disk_usage(ROOT).free<required+256*1024**2:value['alerts'].append('build_capacity_margin')
   try:
    state=json.loads((ROOT/'production/standby_supervisor.json').read_text());folder=Path(state['folder']).absolute();panel=folder/'panel.json'
    if folder.parent!=ROOT/'production' or folder.resolve()!=folder or panel.is_symlink():raise ValueError('unsafe standby panel')
    data=json.loads(panel.read_text());ident=g.identity(state.get('worker_pid'))
    if not standby_ok(state,data,ident,time.time_ns()//1000000) or data.get('risk',{}).get('alerts'):value['alerts'].append('standby_health_unconfirmed')
    current=(state.get('worker_pid'),data.get('missed'),data.get('reconnects'))
    if self.previous is not None and current!=self.previous:value['alerts'].append('standby_operational_counters_changed')
    self.previous=current
   except (OSError,ValueError,TypeError,KeyError):value['alerts'].append('standby_metadata_unavailable')
   return value
 class Journal:
  def __init__(self):self.last=None
  def save(self,state,sample,proc,code=None):
   key=(state,tuple(sample.get('alerts',[])))
   if key==self.last:return
   self.last=key;row={'utc_ns':time.time_ns(),'state':state,'alerts':sample.get('alerts',[]),'worker_pid':None if proc is None else proc.pid,'returncode':code,'scope':'offline_commit_observation_fixture_only'}
   fd=os.open(run/'guard.jsonl',os.O_CREAT|os.O_APPEND|os.O_WRONLY|os.O_NOFOLLOW,0o600)
   with os.fdopen(fd,'a') as f:f.write(json.dumps(row,sort_keys=True)+'\n');f.flush();os.fsync(f.fileno())
 def launch():
  if before!={n:sha(p) for n,p in paths.items()}:raise ValueError('fixture source changed before build')
  cargo=shutil.which('cargo')
  if cargo is None:raise ValueError('cargo unavailable')
  fd=os.open(run/'cargo.log',os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
  env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ('TOKEN','PASSWORD','SECRET','CREDENTIAL','PRIVATE_KEY')) and not k.upper().startswith(('AWS_','AZURE_','GOOGLE_','GH_','GITHUB_'))}
  env.update(CARGO_HOME=str(PROJECT/'cargo_home'),CARGO_NET_OFFLINE='true',CARGO_NET_RETRY='1',CARGO_HTTP_TIMEOUT='15',CARGO_BUILD_JOBS='1',CARGO_TARGET_DIR=str(PROJECT/'target'),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
  with os.fdopen(fd,'w') as log:
   p=subprocess.Popen([*g._idle_io(),cargo,'test','--offline','--locked','--jobs','1','--test','commit_observation','--','--nocapture'],cwd=PROJECT,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,preexec_fn=lambda:os.nice(15))
  ident=g.identity(p.pid)
  if not ident:raise RuntimeError('fixture compiler identity unavailable')
  p.birth=ident['ticks'];return p
 code=g.monitor(Probe(ROOT,EX),Journal(),launch,lambda:False)
 if code!=0 or before!={n:sha(p) for n,p in paths.items()}:raise ValueError('fixture build failed or source changed')
 result={'status':'pass_guarded_offline_rust_fixture_only','source_sha256':before,'cargo_log_sha256':sha(run/'cargo.log'),'guard_log_sha256':sha(run/'guard.jsonl'),'limitations':['No continuous source watcher was used.','Synthetic account states only; no chain, wallet, RPC, transaction or live publisher was accessed.']}
 fd=os.open(run/'manifest.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as stream:json.dump(result,stream,sort_keys=True,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
 print(json.dumps({'status':result['status'],'run':str(run),'manifest_sha256':sha(run/'manifest.json')}),flush=True)
if __name__=='__main__':main()
