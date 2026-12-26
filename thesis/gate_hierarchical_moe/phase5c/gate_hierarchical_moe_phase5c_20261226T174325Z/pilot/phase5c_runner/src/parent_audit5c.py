"""Read-only authentication of accepted Phase 5B evidence, under guard."""
import fcntl,hashlib,json,os,stat,sys,zipfile
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];PARENT=ROOT.parent/'gate_hierarchical_moe_phase5b_20261226T110718Z'
sys.path.insert(0,str(HERE));import guard4b as g
EXPECTED={'DESIGN_FROZEN.json':'d38fd35d64f9e1beaf01cb034f46d9623a766306d51098bb3b2966f9525a6e06','CODE_MANIFEST.json':'f28363766603e538b4190d4641e9b09f15900ce9dae98cec5317e7943b97b3b5','CONFIG_FROZEN.json':'ef965f28997483f3ea64645499333f57f968c66f40e0a9e8720c122d89e9863a','SCIENCE_COMPLETE.json':'78931e3246308c839a6a459fdbf6bace842a9463be569210a87b121b9c319682','receipts/annual/ALL_VERIFIED.json':'0d898dcbbff3205ddbc74ebb58221fd69df4e59555f7dd37fa560ea5c481b78d','numeric/canonical.npz':'877f0463b0f50282cbb68fd012ef4afafa4026506aa9429caeaf1a5a07599a7a','phase5b_expert_complementarity_review_small.zip':'85c17340c565ba71a1238bf7e882d97b6821f1800da9f00f6b68fcff6c6da791','amendments/diagnostic_v1/accepted/phase5b_expert_complementarity_review_small.zip':'2391865201045ffaf57d8dc7888a600f411e3b45fcef396888158023aa664d31'}
def sha(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def guarded():
 pid=int(os.environ.get('PHASE5C_GUARD_PID','0'));ticks=int(os.environ.get('PHASE5C_GUARD_TICKS','0'));fd=int(os.environ.get('PHASE5C_LOCK_FD','-1'));a=g.identity(pid);b=g.identity(os.getpid())
 if not a or not b or a['ticks']!=ticks or fd<3:return False
 recovery=os.environ.get('PHASE5C_RECOVERY_DELEGATE_PID');inspection=os.environ.get('PHASE5C_INSPECT_DELEGATE_PID')
 if recovery is not None and inspection is not None:return False
 delegate=recovery if recovery is not None else inspection
 if delegate is None:
  if b['parent']!=pid or b['session']!=b['pid'] or b['group']!=b['pid']:return False
 else:
  expected=HERE/('recovery_worker5c.py' if recovery is not None else 'supervisor5c.py')
  if Path(sys.argv[0]).resolve()!=expected:return False
  try:worker=int(delegate)
  except ValueError:return False
  owner=g.identity(worker)
  if not owner or b['parent']!=worker or owner['parent']!=pid or owner['session']!=worker or owner['group']!=worker or b['session']!=worker or b['group']!=worker:return False
 try:
  x=os.fstat(fd);y=(ROOT/'guard.lock').stat(follow_symlinks=False)
  if (x.st_dev,x.st_ino)!=(y.st_dev,y.st_ino):return False
  fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB);return True
 except OSError:return False
def zipcheck(path):
 with zipfile.ZipFile(path) as z:
  members=z.infolist();names=[x.filename for x in members]
  if len(set(names))!=len(names) or z.testzip() is not None:raise ValueError('ZIP duplication or CRC failure')
  for x in members:
   p=PurePosixPath(x.filename);mode=(x.external_attr>>16)&0xffff
   if p.is_absolute() or '..' in p.parts or '\\' in x.filename or not stat.S_ISREG(mode) or x.flag_bits&1:raise ValueError('unsafe ZIP member')
  manifest=json.loads(z.read('MANIFEST.json'))
  if set(manifest['members'])!=set(names)-{'MANIFEST.json'}:raise ValueError('ZIP manifest inventory')
  for name,desc in manifest['members'].items():
   b=z.read(name)
   if len(b)!=desc['bytes'] or hashlib.sha256(b).hexdigest()!=desc['sha256']:raise ValueError('ZIP member mismatch')
  return len(names)
def main():
 if not guarded():raise RuntimeError('physical resource guard required')
 if ROOT.resolve()!=ROOT or PARENT.resolve()!=PARENT:raise ValueError('unsafe parent path')
 for name,want in EXPECTED.items():
  p=PARENT/name
  if p.is_symlink() or sha(p)!=want:raise ValueError('parent mismatch: '+name)
 if (PARENT/list(EXPECTED)[-1]).stat().st_size!=3411187 or (PARENT/'phase5b_expert_complementarity_review_small.zip').stat().st_size!=1000890:raise ValueError('parent ZIP size')
 accepted=json.loads((PARENT/'PHASE5B_AMENDED_ACCEPTED.json').read_text())
 if accepted['status']!='PHASE5B_AMENDED_ACCEPTED' or accepted['design_sha256']!=EXPECTED['DESIGN_FROZEN.json'] or accepted['github_commit']!='ec9b764ed252fd1e5aab8e819e6f98c90cbf4399' or 'not satisfied' not in accepted['deviation']:raise ValueError('parent acceptance')
 for name,want in accepted['receipts'].items():
  if sha(PARENT/'amendments/diagnostic_v1'/name)!=want:raise ValueError('parent acceptance receipt mismatch: '+name)
 pub=json.loads((PARENT/'amendments/diagnostic_v1/FINAL_PUBLICATION_VERIFIED.json').read_text())
 if pub['commit']!='ec9b764ed252fd1e5aab8e819e6f98c90cbf4399' or pub['parent']!='6ea4e83f9c6eb1faa4c900c4f15188f3ba6b2729' or pub['remote_blob_sha256']!='all match':raise ValueError('parent publication receipt')
 source=json.loads((PARENT/'CODE_MANIFEST.json').read_text())
 for name,want in source.items():
  p=PARENT/'phase5b_runner'/name
  if p.is_symlink() or sha(p)!=want:raise ValueError('parent source changed: '+name)
 science=json.loads((PARENT/'SCIENCE_COMPLETE.json').read_text())
 for name,want in science['files'].items():
  p=PARENT/name
  if p.is_symlink() or sha(p)!=want:raise ValueError('scientific receipt changed: '+name)
 counts={name:zipcheck(PARENT/name) for name in list(EXPECTED)[-2:]}
 result={'status':'pass_parent_metadata_authentication','protocol_sha256':sha(ROOT/'PROTOCOL.md'),'parent_design_sha256':EXPECTED['DESIGN_FROZEN.json'],'accepted_archive_sha256':EXPECTED[list(EXPECTED)[-1]],'source_files':len(source),'scientific_files':len(science['files']),'archive_members':counts,'limits':'Metadata and hashes only; individual accounts, forecast parity, grid and scientific pipeline remain unverified.'}
 p=ROOT/'receipts/PARENT_METADATA.json';data=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode();fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
 print(json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':main()
