"""Seal the post-science operational correction, without changing science."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import bootstrap5a,lineage5a,snapshot5a

def main():
 target=HERE/'SUCCESSOR_FROZEN.json'
 if target.exists() or target.is_symlink():raise ValueError('successor seal already exists')
 snap=HERE/'original_generation';snapshot=snapshot5a.verify(snap);old=snapshot['design_sha256'];original=json.loads((ROOT/'CODE_MANIFEST.json').read_text())['launch.sh']
 if old!=bootstrap5a.ORIGINAL_DESIGN:raise ValueError('unexpected original design')
 lineage5a.validate(ROOT,snap,original)
 tests=('test_snapshot5a.py','test_lineage5a.py','test_bootstrap5a.py','test_launcher5a.py','test_diffs5a.py')
 for name in tests:subprocess.run([sys.executable,'-I','-B',str(HERE/name)],check=True,timeout=60)
 launcher=bootstrap5a.sha(HERE/'launcher_candidate.sh')
 if launcher==original:raise ValueError('successor launcher unchanged')
 seal={'schema':'phase5a-operational-successor-v1','status':'sealed','original_design_sha256':old,'original_snapshot_receipt_sha256':bootstrap5a.sha(snap/'SNAPSHOT.json'),'launcher_sha256':launcher,'assets':{name:bootstrap5a.sha(ROOT/name) for name in bootstrap5a.ASSETS},'reason':'Connect the missing read-only inspection command while preserving the original scientific generation and every original verification requirement.','scientific_design_changed':False}
 data=(json.dumps(seal,sort_keys=True,indent=2)+'\n').encode();fd,tmp=tempfile.mkstemp(prefix='.successor-seal-',dir=HERE)
 try:
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.link(tmp,target)
 finally:os.unlink(tmp)
 print(json.dumps({'status':'successor_sealed','sha256':hashlib.sha256(data).hexdigest(),'launcher_sha256':launcher,'original_design_sha256':old,'tests':len(tests)}))
if __name__=='__main__':main()
