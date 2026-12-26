"""Verify accepted predecessor receipts, archive manifests and source code."""
import hashlib,json,os,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];EX=ROOT.parent
p5a=EX/'gate_hierarchical_moe_phase5a_20261225T152253Z';p5b=EX/'gate_hierarchical_moe_phase5b_20261226T110718Z';p5c=EX/'gate_hierarchical_moe_phase5c_20261226T174325Z'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
pre=json.loads((ROOT/'receipts/PARENT_IDENTITIES_PRELIMINARY.json').read_text())
if pre['status']!='pass_protocol_hashes_and_zip_crc_only':raise ValueError('parent identities missing')
archive_counts={}
for rel,record in pre['artifacts'].items():
 p=EX/rel
 if p.is_symlink() or sha(p)!=record['sha256']:raise ValueError('parent identity changed '+rel)
 if p.suffix!='.zip':continue
 with zipfile.ZipFile(p) as z:
  manifest=json.loads(z.read('MANIFEST.json'))
  if isinstance(manifest,list):members={v['path']:{'sha256':v['sha256'],'bytes':v['bytes']} for v in manifest}
  else:members=manifest['members']
  names=set(z.namelist())
  if len(members)!=len(names)-1 or set(members)!=names-{'MANIFEST.json'}:raise ValueError('archive manifest inventory '+rel)
  for name,v in members.items():
   b=z.read(name)
   if len(b)!=v['bytes'] or hashlib.sha256(b).hexdigest()!=v['sha256']:raise ValueError('archive member '+rel+' '+name)
  archive_counts[rel]=len(members)
a=json.loads((p5a/'correction_v1/AMENDED_ACCEPTANCE.json').read_text());b=json.loads((p5b/'PHASE5B_AMENDED_ACCEPTED.json').read_text());c=json.loads((p5c/'PHASE5C_COMPLETE.json').read_text())
if a['status']!='PHASE5A_AMENDED_ACCEPTED' or a['archive_sha256']!='144ded3011ab92ed9e6647396ba7f3e15fee5cf26a965a126b6c411e3125ec89':raise ValueError('5A acceptance')
if b['status']!='PHASE5B_AMENDED_ACCEPTED' or b['archive_sha256']!='2391865201045ffaf57d8dc7888a600f411e3b45fcef396888158023aa664d31' or 'not satisfied' not in b['deviation']:raise ValueError('5B acceptance')
if c['status']!='PHASE5C_COMPLETE' or c['design_sha256']!='be72c66864e8486b1c531fb1ce2d66dd896377e62f09be66279e8170d8a9d533' or c['archive_sha256']!='c82645b61218e8ea733af603b88429dbeff28c466a230b05157f08733565ac9b':raise ValueError('5C acceptance')
for name,want in b['receipts'].items():
 if sha(p5b/'amendments/diagnostic_v1'/name)!=want:raise ValueError('5B receipt '+name)
source_counts={}
for parent,runner in ((p5a,'phase5a_runner'),(p5b,'phase5b_runner')):
 manifest=json.loads((parent/'CODE_MANIFEST.json').read_text())
 for name,want in manifest.items():
  path=parent/runner/name
  if path.is_symlink() or sha(path)!=want:raise ValueError('frozen source mismatch '+str(path))
 source_counts[runner]=len(manifest)
manifest=json.loads((p5c/'CODE_MANIFEST.json').read_text())
for name,want in manifest.items():
 path=p5c/name
 if path.is_symlink() or sha(path)!=want:raise ValueError('frozen source mismatch '+str(path))
source_counts['phase5c_runner']=len(manifest)
out={'status':'pass_parent_archive_manifests_acceptance_and_frozen_source','preliminary_sha256':sha(ROOT/'receipts/PARENT_IDENTITIES_PRELIMINARY.json'),'archives':archive_counts,'source_counts':source_counts,'remaining':'Authenticate model inputs, filtered state histories, signal reconstruction, forecast streams, account commitments and market clocks.'}
p=ROOT/'receipts/PARENT_MANIFESTS.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
with os.fdopen(fd,'w') as f:json.dump(out,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(out),flush=True)
