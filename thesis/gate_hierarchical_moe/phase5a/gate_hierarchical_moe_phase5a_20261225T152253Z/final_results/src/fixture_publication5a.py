"""Offline-only fixture publication handlers; never accesses GitHub."""
import hashlib,json,os,shutil,subprocess,tempfile
from pathlib import Path
import publish5a,receipt5a,archive5a
from initial_stage5a import read
from hmmfit5a import _write_once
def once(path,value):_write_once(path,(json.dumps(value,sort_keys=True,allow_nan=False)+'\n').encode())

class FixturePublication:
 def __init__(self,root,context,core):
  self.root=Path(root).resolve(strict=True);self.context=context;self.core=core
  prod=(Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase5a_20261225T152253Z').resolve(strict=True)
  if prod/'tmp' not in self.root.parents or receipt5a._scope(self.root)!='synthetic':raise ValueError('isolated fixture required')
  self.production=prod
 def guard(self):
  if self.context.guard() is not True:raise RuntimeError('fixture guard missing')
 def _snapshot(self,stage):return publish5a.prepare(self.root,stage,synthetic_only=True)
 def _queue_check(self,step,payload,root):
  stage=step.op.removeprefix('queue_');manifest=root/'publication/snapshots'/stage/'EXPORT_MANIFEST.json';allow=root/'publication'/(stage+'_allowlist.json')
  if not manifest.is_file() or manifest.is_symlink() or not allow.is_file() or allow.is_symlink():raise ValueError('synthetic snapshot missing')
  snapshot=self._snapshot(stage)
  if payload['metadata']!={'scope':'synthetic-only','stage':stage,'design_sha256':self.core.design()} or len(snapshot)<2 or receipt5a.sha(manifest)!=payload['artifacts'][str(manifest.relative_to(root))]['sha256']:raise ValueError('synthetic snapshot changed')
 def enqueue(self,step,prior):
  self.guard();stage=step.op.removeprefix('queue_');self._snapshot(stage);manifest=self.root/'publication/snapshots'/stage/'EXPORT_MANIFEST.json'
  receipt5a.commit(self.root,step,prior,artifacts=[str(manifest.relative_to(self.root))],metadata={'scope':'synthetic-only','stage':stage,'design_sha256':self.core.design()},scientific_check=self._queue_check)
 def _run_local_git(self):
  self.guard();target=self.root/'publication/synthetic_git_receipt.json'
  if target.exists():return read(target)
  src=self.production.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z/publication/checkout/thesis/publication/publish.py'
  if receipt5a.sha(src)!=publish5a.RULES['thesis/publication/publish.py']:raise ValueError('scoped publication source changed')
  workflow=self.root/'publication/synthetic_workflow.py';workflow.write_bytes(src.read_bytes())
  tmp=self.root/'tmp';tmp.mkdir(exist_ok=True);mount=tmp/'git_mount';mount.mkdir(exist_ok=True);(mount/'_venv').mkdir(exist_ok=True);(mount/'_home').mkdir(exist_ok=True);(mount/'_tmp').mkdir(exist_ok=True);(mount/'fixture').mkdir(exist_ok=True);(mount/'git_work').mkdir(exist_ok=True)
  # Git repositories must never be initialized anywhere inside TradingUni.
  # This private directory persists outside the workspace for later recheck.
  scratch=publish5a._checkout_base(self.root,create=True)
  venv=self.production.parent/'macrohft_benchmark/.venv311';bwrap=shutil.which('bwrap')
  if not bwrap:raise RuntimeError('bubblewrap required for synthetic publication')
  parent=os.readlink('/proc/self/ns/net');workspace=self.production.parent.parent
  args=[bwrap,'--ro-bind','/','/','--dev','/dev','--bind',str(mount),'/tmp','--bind',str(self.root),'/tmp/fixture','--bind',str(scratch),'/tmp/git_work','--ro-bind',str(venv),'/tmp/_venv','--tmpfs',str(workspace),'--unshare-net','--chdir','/tmp/fixture','--setenv','HOME','/tmp/_home','--setenv','TMPDIR','/tmp/_tmp','--setenv','GIT_CONFIG_NOSYSTEM','1','--setenv','PHASE5A_PARENT_NETNS',parent,'--','/tmp/_venv/bin/python','-I','-B','/tmp/fixture/phase5a_runner/src/fixture_git5a.py','/tmp/fixture','/tmp/git_work']
  proc=subprocess.run(args,capture_output=True,text=True,timeout=600)
  if proc.returncode:raise RuntimeError('offline local Git rehearsal failed: '+proc.stderr[-3000:])
  result=json.loads(proc.stdout.strip().splitlines()[-1]);result['local_git_path']=str(scratch);once(target,result);return result
 def _publication_check(self,step,payload,root):
  r=read(root/'publication/synthetic_git_receipt.json')
  if r.get('status')!='pass' or r.get('scope')!='synthetic-only' or r.get('network_isolated') is not True or r.get('remote_type')!='disposable local Git repository' or set(r.get('milestones',{}))!=set(publish5a.STAGES):raise ValueError('synthetic publication verification')
  git_root=Path(r['local_git_path']);tmp_root=Path('/tmp').resolve()
  if not git_root.is_dir() or git_root.is_symlink() or git_root.resolve()!=git_root or git_root.parent!=tmp_root or git_root!=publish5a._checkout_base(root,create=False):raise ValueError('unsafe synthetic Git path')
  checkout=git_root/'checkout';bare=git_root/'remote.git'
  if checkout.is_symlink() or bare.is_symlink() or not (bare/'HEAD').is_file():raise ValueError('synthetic local Git missing')
  def git(*args):return publish5a.command(checkout,'git',*args).decode().strip()
  if git('remote','get-url','origin')!='../remote.git' or git('remote','get-url','--push','origin')!='../remote.git':raise ValueError('synthetic Git remote is not local')
  remote=git('ls-remote','--heads','origin','refs/heads/main').split()[0]
  previous=None
  for stage in publish5a.STAGES:
   commit=r['milestones'][stage]['commit'];snapshot=self._snapshot(stage);prefix='synthetic/phase5a_rehearsal/'+stage+'/'
   if r['milestones'][stage]['files']!=len(snapshot) or git('merge-base',commit,remote)!=commit or (previous and git('merge-base',previous,commit)!=previous):raise ValueError('synthetic Git ancestry')
   publish5a.verify_bytes(checkout,commit,snapshot,prefix);previous=commit
 def verify_publication(self,step,prior):
  self._run_local_git();receipt5a.commit(self.root,step,prior,artifacts=['publication/synthetic_git_receipt.json'],metadata={'scope':'synthetic-only','design_sha256':self.core.design()},scientific_check=self._publication_check)
 def _terminal(self):
  self.guard();sc=read(self.root/'SCIENCE_COMPLETE.json');ar=read(self.root/'ARCHIVE_VERIFIED.json');git=read(self.root/'publication/synthetic_git_receipt.json')
  if sc.get('status')!='pass' or sc.get('scope')!='synthetic-only' or ar.get('status')!='pass' or ar.get('science_sha256')!=receipt5a.sha(self.root/'SCIENCE_COMPLETE.json') or archive5a.verify_zip(self.root/archive5a.NAME)!=ar.get('members') or ar.get('sha256')!=receipt5a.sha(self.root/archive5a.NAME) or git.get('status')!='pass' or git.get('network_isolated') is not True:raise ValueError('synthetic terminal prerequisites')
  return {'status':'pass_synthetic_terminal','scope':'synthetic-only','science_sha256':receipt5a.sha(self.root/'SCIENCE_COMPLETE.json'),'archive_sha256':receipt5a.sha(self.root/archive5a.NAME),'git_receipt_sha256':receipt5a.sha(self.root/'publication/synthetic_git_receipt.json')}
 def _final_check(self,step,payload,root):
  if read(root/'SYNTHETIC_TERMINAL.json')!=self._terminal() or (root/'PHASE5A_COMPLETE.json').exists():raise ValueError('synthetic terminal identity')
 def verify_final(self,step,prior):
  once(self.root/'SYNTHETIC_TERMINAL.json',self._terminal());receipt5a.commit(self.root,step,prior,artifacts=['SYNTHETIC_TERMINAL.json'],metadata={'scope':'synthetic-only','design_sha256':self.core.design()},scientific_check=self._final_check)
 def check(self,step,prior):
  if step.op.startswith('queue_'):fn=self._queue_check
  elif step.op=='verify_publication':fn=self._publication_check
  elif step.op=='verify_final':fn=self._final_check
  else:raise ValueError('not fixture publication')
  return receipt5a.read_verified(self.root,step,prior,scientific_check=fn)
OPS=frozenset({'queue_implementation','queue_pilot','queue_final_results','verify_publication','verify_final'})
def build(root,context,core):
 h=FixturePublication(root,context,core)
 return {name:(h.enqueue if name.startswith('queue_') else getattr(h,name)) for name in OPS},h.check
