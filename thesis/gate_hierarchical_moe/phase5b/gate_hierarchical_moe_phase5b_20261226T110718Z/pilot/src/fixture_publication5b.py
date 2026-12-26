"""Exercise the real export preparation with a disposable local-only Git remote."""
import json,os,subprocess
from pathlib import Path
import fit_stage5b,publish5b,receipt5b,store5b
OPS=frozenset(('queue_implementation','queue_pilot','queue_final_results','verify_publication','verify_final'))
class FixturePublication:
 def __init__(self,root,guard):self.root=Path(root).resolve(strict=True);self.guard=guard;self.base=self.root/'fixture_git';self.work=self.base/'work';self.bare=self.base/'remote.git'
 def _guard(self):
  if self.guard() is not True or receipt5b._scope(self.root)!='synthetic':raise RuntimeError('fixture publication scope')
 def git(self,cwd,*args):
  env=dict(os.environ,GIT_CONFIG_GLOBAL='/dev/null',GIT_CONFIG_NOSYSTEM='1',GIT_TERMINAL_PROMPT='0');p=subprocess.run(['git',*args],cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
  if p.returncode:raise RuntimeError('fixture git failed: '+p.stderr.decode(errors='replace')[-1000:])
  return p.stdout.decode().strip()
 def _setup(self):
  self._guard();self.base.mkdir(parents=True,exist_ok=True)
  if not self.bare.exists():
   self.git(self.base,'init','--bare','--initial-branch=main',str(self.bare));self.git(self.base,'clone',str(self.bare),str(self.work));self.git(self.work,'config','user.name','Phase 5B Fixture');self.git(self.work,'config','user.email','fixture@example.invalid');self.git(self.work,'config','core.hooksPath','/dev/null');(self.work/'README.md').write_text('Synthetic local-only rehearsal.\n');self.git(self.work,'add','README.md');self.git(self.work,'commit','-m','synthetic base');self.git(self.work,'push','origin','HEAD:refs/heads/main')
  if not self.work.is_dir() or self.work.is_symlink() or self.bare.is_symlink() or self.git(self.work,'remote','get-url','origin')!=str(self.bare):raise ValueError('fixture Git destination')
 def _stage(self,stage):
  self._guard();self._setup();payload=publish5b.prepare(self.root,stage);prefix=publish5b._dest(self.root)+stage+'/';allowed={prefix+n for n in payload};receipt=self.root/'publication/receipts'/f'{stage}.json'
  if receipt.exists():
   r=json.loads(receipt.read_text());commit=r['commit'];remote=self.git(self.bare,'rev-parse','refs/heads/main')
   if r.get('status')!='verified_local_only' or self.git(self.work,'merge-base',commit,remote)!=commit or set(self.git(self.work,'ls-tree','-r','--name-only',commit,'--',prefix).splitlines())!=allowed:raise ValueError('fixture publication receipt')
   publish5b.verify_bytes(self.work,commit,payload,prefix);return r
  if self.git(self.work,'status','--porcelain','--untracked-files=all'):raise ValueError('fixture checkout is dirty')
  for name,data in payload.items():
   target=self.work/(prefix+name)
   if target.is_symlink() or target.exists():raise ValueError('fixture export would overwrite')
   target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
  self.git(self.work,'add','--',*sorted(allowed));staged=set(self.git(self.work,'diff','--cached','--name-only').splitlines())
  if staged!=allowed:raise ValueError('fixture staging scope')
  self.git(self.work,'commit','-m','synthetic '+stage);commit=self.git(self.work,'rev-parse','HEAD');self.git(self.work,'push','origin','HEAD:refs/heads/main');remote=self.git(self.bare,'rev-parse','refs/heads/main')
  if commit!=remote or set(self.git(self.work,'diff','--name-only',commit+'^',commit).splitlines())!=allowed:raise ValueError('fixture remote or scope mismatch')
  self.git(self.work,'fetch','origin','main');publish5b.verify_bytes(self.work,commit,payload,prefix);r={'status':'verified_local_only','scope':'synthetic-only','stage':stage,'commit':commit,'verified_files':len(payload)};store5b.put_once(receipt,store5b.encode(r));return r
 def _artifacts(self,step):
  if step.op.startswith('queue_'):return [f"publication/receipts/{step.op.removeprefix('queue_')}.json"]
  if step.op=='verify_publication':return ['SYNTHETIC_GIT_VERIFIED.json']
  if step.op=='verify_final':return ['SYNTHETIC_TERMINAL.json']
  raise ValueError('unknown fixture publication stage')
 def _validate(self,step,payload,root):
  self._guard()
  if root!=self.root or set(payload['artifacts'])!=set(self._artifacts(step)):raise ValueError('fixture publication receipt')
  if step.op.startswith('queue_'):self._stage(step.op.removeprefix('queue_'))
  elif step.op=='verify_publication':
   m=json.loads((root/'SYNTHETIC_GIT_VERIFIED.json').read_text())
   if m.get('status')!='pass_local_only_git' or m.get('scope')!='synthetic-only' or set(m['stages'])!=set(publish5b.STAGES):raise ValueError('fixture Git verification')
   for stage in publish5b.STAGES:
    if self._stage(stage)['commit']!=m['stages'][stage]:raise ValueError('fixture Git commit changed')
  elif step.op=='verify_final':
   m=json.loads((root/'SYNTHETIC_TERMINAL.json').read_text())
   if m.get('status')!='pass_synthetic_terminal' or m.get('scope')!='synthetic-only' or any(m['receipts'][name]!=fit_stage5b.bytes_sha(root/name) for name in ('SCIENCE_COMPLETE.json','ARCHIVE_VERIFIED.json','SYNTHETIC_GIT_VERIFIED.json')):raise ValueError('fixture terminal evidence')
 def run(self,step,prior):
  self._guard()
  if step.op.startswith('queue_'):self._stage(step.op.removeprefix('queue_'))
  elif step.op=='verify_publication':
   refs={stage:self._stage(stage)['commit'] for stage in publish5b.STAGES};store5b.put_once(self.root/'SYNTHETIC_GIT_VERIFIED.json',store5b.encode({'status':'pass_local_only_git','scope':'synthetic-only','stages':refs}))
  elif step.op=='verify_final':
   names=('SCIENCE_COMPLETE.json','ARCHIVE_VERIFIED.json','SYNTHETIC_GIT_VERIFIED.json');store5b.put_once(self.root/'SYNTHETIC_TERMINAL.json',store5b.encode({'status':'pass_synthetic_terminal','scope':'synthetic-only','receipts':{n:fit_stage5b.bytes_sha(self.root/n) for n in names}}))
  else:raise ValueError('unknown fixture publication stage')
  receipt5b.commit(self.root,step,prior,artifacts=self._artifacts(step),metadata={'scope':'synthetic-only'},scientific_check=self._validate)
 def check(self,step,prior):return receipt5b.read_verified(self.root,step,prior,scientific_check=self._validate)
 def handlers(self):return {op:self.run for op in OPS}
