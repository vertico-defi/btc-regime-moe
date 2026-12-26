"""Check protocol-specified parent identities and review ZIP integrity."""
import hashlib,json,stat,sys,zipfile,os
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];EX=ROOT.parent
p5a=EX/'gate_hierarchical_moe_phase5a_20261225T152253Z';p5b=EX/'gate_hierarchical_moe_phase5b_20261226T110718Z';p5c=EX/'gate_hierarchical_moe_phase5c_20261226T174325Z';p4b=EX/'gate_hierarchical_moe_phase4b_20261225T084552Z'
expected=[(p5a/'DESIGN_FROZEN.json','54c2b5da917c6bd0b1be1d1ae61b229ebadfe2c595d1b8b99248bf7ffc402cd9'),(p5a/'CODE_MANIFEST.json','0ceaa5b93788c13fcd874b9e94b9d04e5da9317be87a81020c38eedf51642e9f'),(p5a/'correction_v1/phase5a_annual_correction_review_small.zip','144ded3011ab92ed9e6647396ba7f3e15fee5cf26a965a126b6c411e3125ec89'),(p5b/'DESIGN_FROZEN.json','d38fd35d64f9e1beaf01cb034f46d9623a766306d51098bb3b2966f9525a6e06'),(p5b/'CODE_MANIFEST.json','f28363766603e538b4190d4641e9b09f15900ce9dae98cec5317e7943b97b3b5'),(p5b/'SCIENCE_COMPLETE.json','78931e3246308c839a6a459fdbf6bace842a9463be569210a87b121b9c319682'),(p5b/'amendments/diagnostic_v1/accepted/phase5b_expert_complementarity_review_small.zip','2391865201045ffaf57d8dc7888a600f411e3b45fcef396888158023aa664d31'),(p5c/'DESIGN_FROZEN.json','be72c66864e8486b1c531fb1ce2d66dd896377e62f09be66279e8170d8a9d533'),(p5c/'SCIENCE_COMPLETE.json','b124bc9f07bc8e492b9dc3dd0622b48f7826f6efff7e94a5c8b2d93ecbd27e58'),(p5c/'review/accepted/phase5c_e5_neutral_control_review_small.zip','c82645b61218e8ea733af603b88429dbeff28c466a230b05157f08733565ac9b'),(p4b/'CODE_MANIFEST.json','db493291dd23caa784bcf070025fd2c9999c3c34a350719d78efd521abcec5b5')]
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
results={}
for p,want in expected:
 if p.is_symlink() or not p.is_file():raise ValueError('missing or unsafe predecessor '+str(p))
 got=sha(p)
 if got!=want:raise ValueError('predecessor hash mismatch '+str(p)+' '+got)
 item={'sha256':got,'bytes':p.stat().st_size}
 if p.suffix=='.zip':
  with zipfile.ZipFile(p) as z:
   members=z.infolist();names=[x.filename for x in members]
   if len(names)!=len(set(names)) or z.testzip() is not None:raise ValueError('archive CRC or duplicate paths '+str(p))
   for x in members:
    n=PurePosixPath(x.filename);mode=(x.external_attr>>16)&0xffff
    if n.is_absolute() or '..' in n.parts or '\\' in x.filename or (mode and stat.S_ISLNK(mode)):raise ValueError('unsafe archive member '+x.filename)
   item['members']=len(names);item['crc']='pass';item['manifest_candidates']=[n for n in names if n.lower().endswith('manifest.json')]
 results[str(p.relative_to(EX))]=item
out={'status':'pass_protocol_hashes_and_zip_crc_only','protocol_sha256':sha(ROOT/'PROTOCOL.md'),'artifacts':results,'remaining':'Verify archive member manifests, acceptance records and source bindings; no forecasts or accounts checked.'}
p=ROOT/'receipts/PARENT_IDENTITIES_PRELIMINARY.json';data=(json.dumps(out,sort_keys=True,indent=2)+'\n').encode();fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
print(json.dumps(out),flush=True)
