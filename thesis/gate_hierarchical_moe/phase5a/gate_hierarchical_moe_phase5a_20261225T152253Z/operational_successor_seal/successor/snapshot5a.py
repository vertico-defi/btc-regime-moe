"""Preserve and authenticate the immutable pre-amendment Phase 5A runner.

This copies only frozen source and small public provenance receipts. It neither
opens historical observations nor changes scientific artifacts.
"""
import hashlib,json,os,shutil,stat,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
DEST=ROOT/'inspection/successor/original_generation'

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def regular(path):
 if path.is_symlink() or not path.is_file() or path.resolve()!=path:raise ValueError('unsafe file '+str(path))
 return path

def verify(base):
 receipt=json.loads(regular(base/'SNAPSHOT.json').read_text())
 design=json.loads(regular(base/'DESIGN_FROZEN.json').read_text())
 manifest=json.loads(regular(base/'CODE_MANIFEST.json').read_text())
 if receipt['design_sha256']!=sha(base/'DESIGN_FROZEN.json') or manifest!=design['source_sha256']:raise ValueError('snapshot design identity')
 actual={str(p.relative_to(base/'runner')) for p in (base/'runner/src').iterdir()};expected={n for n in manifest if n.startswith('src/')}
 if actual!=expected:raise ValueError('snapshot source inventory')
 for name,want in manifest.items():
  if sha(regular(base/'runner'/name))!=want:raise ValueError('snapshot source changed '+name)
 for name,want in receipt['evidence_sha256'].items():
  if sha(regular(base/name))!=want:raise ValueError('snapshot evidence changed '+name)
 return receipt

def main():
 if DEST.exists():
  print(json.dumps(verify(DEST),sort_keys=True));return
 manifest=json.loads(regular(ROOT/'CODE_MANIFEST.json').read_text());design=json.loads(regular(ROOT/'DESIGN_FROZEN.json').read_text())
 if design['source_sha256']!=manifest:raise ValueError('live manifest mismatch')
 live=ROOT/'phase5a_runner';actual={str(p.relative_to(live)) for p in (live/'src').iterdir()};expected={n for n in manifest if n.startswith('src/')}
 if actual!=expected:raise ValueError('live inventory mismatch')
 names=['PROTOCOL.md','DESIGN_FROZEN.json','CODE_MANIFEST.json','CONFIG_FROZEN.json','SCIENCE_COMPLETE.json','ARCHIVE_VERIFIED.json','GITHUB_VERIFIED.json','PHASE5A_COMPLETE.json']
 parent=DEST.parent;tmp=Path(tempfile.mkdtemp(prefix='.original-',dir=parent))
 try:
  for name,want in manifest.items():
   p=regular(live/name)
   if sha(p)!=want:raise ValueError('live frozen source changed '+name)
   q=tmp/'runner'/name;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q);os.chmod(q,0o400)
  evidence={}
  for name in names:
   p=regular(ROOT/name);q=tmp/name;shutil.copyfile(p,q);os.chmod(q,0o400);evidence[name]=sha(p)
  receipt={'schema':'phase5a-original-generation-snapshot-v1','status':'preserved','design_sha256':evidence['DESIGN_FROZEN.json'],'evidence_sha256':evidence,'source_count':len(manifest),'purpose':'Preserve original scientific generation before evaluating a separately sealed operational successor.'}
  (tmp/'SNAPSHOT.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');os.chmod(tmp/'SNAPSHOT.json',0o400)
  verify(tmp)
  for path in sorted([p for p in tmp.rglob('*') if p.is_dir()],key=lambda p:len(p.parts),reverse=True):os.chmod(path,0o500)
  os.chmod(tmp,0o500);os.rename(tmp,DEST)
  print(json.dumps(verify(DEST),sort_keys=True))
 except BaseException:
  shutil.rmtree(tmp,ignore_errors=True);raise
if __name__=='__main__':main()
