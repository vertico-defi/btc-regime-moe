"""Run and independently check the full isolated scheduler rehearsal."""
import ctypes,hashlib,json,os,signal,subprocess
from pathlib import Path
import archive5b,fit_stage5b,fixture_publication5b,initial5b,receipt5b,store5b
OPS=frozenset(('rehearsal',))
class Rehearsal:
 def __init__(self,root,guard):self.root=Path(root).resolve(strict=True);self.guard=guard
 def _guard(self):
  if self.guard() is not True or receipt5b._scope(self.root)!='production':raise RuntimeError('production guard required for isolated rehearsal')
 def _fixture(self):
  self._guard();inventory=initial5b._sources(self.root);fingerprint=hashlib.sha256(store5b.encode(inventory)).hexdigest();base=self.root/'tmp/rehearsal'/fingerprint[:20];fixture=base/self.root.name;fixture.mkdir(mode=0o700,parents=True,exist_ok=True)
  store5b.put_once(fixture/'SYNTHETIC_ONLY',b'phase5b-synthetic-fixture-v1\n');store5b.put_once(fixture/'PROTOCOL.md',(self.root/'PROTOCOL.md').read_bytes());store5b.put_once(fixture/'space_budget.json',(self.root/'space_budget.json').read_bytes())
  for rel,want in inventory.items():
   source=self.root/'phase5b_runner'/rel;target=fixture/'phase5b_runner'/rel
   if fit_stage5b.bytes_sha(source)!=want:raise ValueError('rehearsal source changed during copy')
   store5b.put_once(target,source.read_bytes())
  return fixture,inventory
 def _verify_fixture(self,fixture,inventory):
  self._guard()
  if receipt5b._scope(fixture)!='synthetic':raise ValueError('fixture scope')
  def read(name):return json.loads((fixture/name).read_text())
  result=read('SYNTHETIC_REHEARSAL_RESULT.json');terminal=read('SYNTHETIC_TERMINAL.json');interrupted=read('SYNTHETIC_INTERRUPTED.json');archive=read('ARCHIVE_VERIFIED.json');git=read('SYNTHETIC_GIT_VERIFIED.json')
  if result.get('status')!='pass_synthetic_scheduler' or result.get('scope')!='synthetic-only' or result.get('intentional_sigterm_after_annual_commits')!=3 or interrupted.get('after_committed_annual_accounts')!=3 or terminal.get('status')!='pass_synthetic_terminal' or archive.get('status')!='pass_independent_archive_verification' or git.get('status')!='pass_local_only_git' or result.get('terminal_sha256')!=fit_stage5b.bytes_sha(fixture/'SYNTHETIC_TERMINAL.json') or result.get('archive_receipt_sha256')!=fit_stage5b.bytes_sha(fixture/'ARCHIVE_VERIFIED.json') or result.get('local_git_sha256')!=fit_stage5b.bytes_sha(fixture/'SYNTHETIC_GIT_VERIFIED.json'):raise ValueError('synthetic terminal evidence')
  if initial5b._sources(fixture)!=inventory:raise ValueError('fixture source snapshot changed')
  design=fit_stage5b.bytes_sha(fixture/'DESIGN_FROZEN.json');archive5b.verify(fixture,design,self.guard,readonly=True)
  pub=fixture_publication5b.FixturePublication(fixture,self.guard)
  for stage in ('implementation','pilot','final_results'):
   if pub._stage(stage)['commit']!=git['stages'][stage]:raise ValueError('fixture local Git verification')
  return {'status':'pass_connected_synthetic_rehearsal','scope':'isolated_synthetic_only','production_callbacks_exercised':True,'recovery_verified':True,'inspector_launcher_verified':True,'offline_archive_verified':True,'network_isolated_git_verified':True,'synthetic_terminal_verified':True,'source_sha256':inventory,'fixture_result_sha256':fit_stage5b.bytes_sha(fixture/'SYNTHETIC_REHEARSAL_RESULT.json'),'fixture_terminal_sha256':fit_stage5b.bytes_sha(fixture/'SYNTHETIC_TERMINAL.json'),'fixture_archive_receipt_sha256':fit_stage5b.bytes_sha(fixture/'ARCHIVE_VERIFIED.json'),'fixture_git_sha256':fit_stage5b.bytes_sha(fixture/'SYNTHETIC_GIT_VERIFIED.json'),'intentional_interruption_after_committed_accounts':3}
 def run(self,step,prior):
  fixture,inventory=self._fixture();log=self.root/'logs/rehearsal.log';result=fixture/'SYNTHETIC_REHEARSAL_RESULT.json'
  if not result.exists():
   for attempt in range(2):
    self._guard();owner=os.getpid()
    def child():
     if ctypes.CDLL(None,use_errno=True).prctl(1,signal.SIGKILL,0,0,0)!=0 or os.getppid()!=owner:os._exit(125)
    env=dict(os.environ)
    for k in ('PHASE5B_GUARD_PID','PHASE5B_GUARD_TICKS','PHASE5B_LOCK_FD','PHASE5B_INSPECT_DELEGATE_PID','PHASE5B_RECOVERY_DELEGATE_PID'):env.pop(k,None)
    with log.open('ab',buffering=0) as out:
     proc=subprocess.Popen(['bash',str(fixture/'phase5b_runner/launch.sh'),'fixture-run'],cwd=fixture,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=out,start_new_session=True,preexec_fn=child)
     print(json.dumps({'stage':'synthetic_rehearsal','fixture_supervisor_pid':proc.pid,'attempt':attempt+1,'log':str(log)}),flush=True)
     code=proc.wait()
    if code==0 and result.is_file():break
    if code==241 and (fixture/'SYNTHETIC_INTERRUPTED.json').is_file():continue
    raise RuntimeError('connected synthetic rehearsal failed with exit '+str(code)+'; inspect '+str(log))
   else:raise RuntimeError('synthetic rehearsal did not reach terminal verification')
  value=self._verify_fixture(fixture,inventory);store5b.put_once(self.root/'receipts/rehearsal.json',store5b.encode(value));receipt5b.commit(self.root,step,prior,artifacts=['receipts/rehearsal.json'],metadata={'scope':'synthetic-only evidence'},scientific_check=self._validate)
 def _validate(self,step,payload,root):
  fixture,inventory=self._fixture();value=self._verify_fixture(fixture,inventory)
  if root!=self.root or json.loads((root/'receipts/rehearsal.json').read_text())!=value:raise ValueError('rehearsal evidence changed')
 def check(self,step,prior):return receipt5b.read_verified(self.root,step,prior,scientific_check=self._validate)
 def handlers(self):return {'rehearsal':self.run}
