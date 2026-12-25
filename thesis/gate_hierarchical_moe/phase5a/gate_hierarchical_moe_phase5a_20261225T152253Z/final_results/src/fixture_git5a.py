"""Disposable local Git publication verification, executable only offline."""
import importlib.util,json,os,shutil,subprocess,sys
from pathlib import Path

def run(root,base):
 root=Path(root).resolve();base=Path(base).resolve();parent=os.environ.get('PHASE5A_PARENT_NETNS')
 if not parent or os.readlink('/proc/self/ns/net')==parent:raise ValueError('fixture Git requires isolated network namespace')
 if not (root/'SYNTHETIC_ONLY').is_file():raise ValueError('missing synthetic fixture marker')
 sys.path.insert(0,str(root/'phase5a_runner/src'))
 import publish5a
 if base!=Path('/tmp/git_work') or base==root or root in base.parents or not base.is_dir():raise ValueError('local Git fixture must use the isolated /tmp mount')
 bare=base/'remote.git';checkout=base/'checkout'
 def git(cwd,*args):
  p=subprocess.run(['git',*args],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
  if p.returncode:raise RuntimeError('local fixture git '+args[0]+': '+p.stderr.decode(errors='replace')[-1000:])
  return p.stdout.decode().strip()
 git(base,'init','--bare','--initial-branch=main',str(bare));git(base,'clone',str(bare),str(checkout));git(checkout,'remote','set-url','origin','../remote.git');git(checkout,'config','user.name','Synthetic Fixture');git(checkout,'config','user.email','fixture@example.invalid')
 (checkout/'fixture.txt').write_text('Synthetic-only local repository.\n');git(checkout,'add','fixture.txt');git(checkout,'commit','-m','synthetic fixture base');git(checkout,'push','origin','HEAD:refs/heads/main')
 workflow=root/'publication/synthetic_workflow.py';spec=importlib.util.spec_from_file_location('synthetic_scoped_workflow',workflow);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 module.remote_ok=lambda fetch,push: fetch=='../remote.git' and push=='../remote.git'
 receipts={}
 for stage in publish5a.STAGES:
  folder=root/'publication/snapshots'/stage;manifest=json.loads((folder/'EXPORT_MANIFEST.json').read_text());payload={name:(folder/name).read_bytes() for name in manifest['files']};payload['EXPORT_MANIFEST.json']=(folder/'EXPORT_MANIFEST.json').read_bytes()
  prefix='synthetic/phase5a_rehearsal/'+stage+'/'
  paths=[]
  for name,data in sorted(payload.items()):
   p=checkout/(prefix+name);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);paths.append(prefix+name)
  dry=module.publish(checkout,paths,'synthetic '+stage,dry_run=True)
  if dry['status']!='dry_run':raise ValueError('synthetic dry run')
  result=module.publish(checkout,paths,'synthetic '+stage)
  if result['status']!='published':raise ValueError('synthetic commit')
  commit=result['commit'];remote=git(checkout,'ls-remote','--heads','origin','refs/heads/main').split()[0]
  if remote!=commit:raise ValueError('synthetic remote head')
  git(checkout,'fetch','--no-tags','origin','refs/heads/main')
  if git(checkout,'rev-parse','FETCH_HEAD')!=commit:raise ValueError('synthetic fetch')
  publish5a.verify_bytes(checkout,commit,payload,prefix)
  receipts[stage]={'commit':commit,'files':len(payload)}
 return {'status':'pass','scope':'synthetic-only','network_isolated':True,'remote_type':'disposable local Git repository','milestones':receipts}
if __name__=='__main__':print(json.dumps(run(sys.argv[1],sys.argv[2]),sort_keys=True))
