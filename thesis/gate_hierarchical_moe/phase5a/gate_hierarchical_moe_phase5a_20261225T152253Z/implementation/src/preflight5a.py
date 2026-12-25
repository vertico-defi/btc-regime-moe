"""Guarded authentication of immutable Phase 5A predecessor artifacts."""
import hashlib,json,os,tempfile,zipfile
from pathlib import Path,PurePosixPath

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('preflight requires owned resource guard')
 base=root.parent; p4b=base/'gate_hierarchical_moe_phase4b_20261225T084552Z'; p4a=base/'gate_hierarchical_moe_phase4a_20261224T143203Z'; p2=base/'gate_hierarchical_moe_phase2_20261221T095433Z'
 expected={
  p4b/'phase4b_crossed_seed_review_small.zip':'5ae627046d491b72e875949891e6e62c5cc0d125e8a64bb9e1f6d56d9d1e4aa7',
  p4b/'PROTOCOL.md':'cd1f4fa0808d5d5cd03ec47d8f9def6758f9be8e323335086522558494e23e0c',
  p4b/'CODE_MANIFEST.json':'db493291dd23caa784bcf070025fd2c9999c3c34a350719d78efd521abcec5b5',
  p4b/'DESIGN_FROZEN.json':'d92f9589fd07c25f75a79e674e5bc9cd6951b46c9736bee8865d7bfdc347baa7',
  p4b/'CONFIG_FROZEN.json':'5565b79fb7394b02e66cfafef620bc427854619a811f4dd97eddeea0b070848a',
  p4b/'receipts/annual/ALL_VERIFIED.json':'76f363745aa921424cbcd4f9e754452cfad24ab5cf7c73de6b0a0a776538a9cb',
  p4b/'review/numeric/canonical.npz':'4a8781a074ce3d3c2fe471809648f2aeaf8f7395cfe7bde8df50b924339fb782',
  p4b/'review/tables/intervals.json':'abd8e69cef1101ceb48cf076f6576c096973e7b0fd47e7438785bf86803096a3',
  p4a/'DESIGN_FROZEN.json':'4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37',
  p4a/'SCIENCE_COMPLETE.json':'22d7f120d46affa5bc3974d34709fa374d1f5cf8e4cfc15ab6364fa6c23fbda0',
  p4a/'phase4a_feature_expansion_review_small.zip':'287fe175140c54f8f088d4e9c8008ab8472b723b9c547ff644f1d8aa2ccff3cf',
  p2/'data/development_features.npz':'a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff'}
 observed={}
 for p,want in expected.items():
  if ctx.guard() is not True:raise RuntimeError('lost resource guard')
  if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing input '+str(p))
  got=sha(p)
  if got!=want:raise ValueError('source hash mismatch '+str(p)+' '+got)
  observed[str(p.relative_to(base))]=got
 archive=p4b/'phase4b_crossed_seed_review_small.zip'
 with zipfile.ZipFile(archive) as z:
  names=z.namelist()
  if len(names)!=len(set(names)) or len(names)!=156:raise ValueError('predecessor archive inventory')
  for n in names:
   q=PurePosixPath(n)
   if q.is_absolute() or '..' in q.parts or '\\' in n:raise ValueError('unsafe archive member '+n)
  if z.testzip() is not None:raise ValueError('predecessor archive CRC')
  manifest=json.loads(z.read('MANIFEST.json'))
  if len(manifest)!=155 or {x['path'] for x in manifest}!=set(names)-{'MANIFEST.json'}:raise ValueError('predecessor archive manifest')
  for item in manifest:
   data=z.read(item['path'])
   if len(data)!=item['bytes'] or hashlib.sha256(data).hexdigest()!=item['sha256']:raise ValueError('archive hash '+item['path'])
 manifest=json.loads((p4b/'CODE_MANIFEST.json').read_text());kit=p4b/'phase4b_runner'
 if len(manifest)!=112:raise ValueError('predecessor source count')
 for name,want in manifest.items():
  p=kit/name
  if p.is_symlink() or p.resolve()!=p or sha(p)!=want:raise ValueError('predecessor runner changed '+name)
 completed=json.loads((p4b/'PHASE4B_COMPLETE.json').read_text())
 if completed.get('status')!='PHASE4B_COMPLETE':raise ValueError('parent completion missing')
 for name,want in completed['receipts'].items():
  if sha(p4b/name)!=want:raise ValueError('parent receipt changed '+name)
 result={'status':'pass_preliminary_authentication','source_hashes':observed,'archive_members':155,'runner_files':112,'scope':'initial predecessor authentication only; inherited parity and full protocol checks remain required'}
 path=root/'receipts/preliminary_authentication.json';data=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
 if path.exists():
  if path.read_bytes()!=data:raise ValueError('existing preliminary receipt mismatch')
 else:
  fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.preflight-')
  try:
   with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
   os.link(tmp,path)
  finally:Path(tmp).unlink(missing_ok=True)
 print(json.dumps({'stage':'preliminary_authentication','status':'verified','archive_members':155,'runner_files':112}),flush=True)
