"""Validate both generations for a narrowly scoped launcher successor.

The original design and scientific inputs retain their original identities;
only the launcher may differ, and only by the sealed successor hash. No model,
forecast, replay, original receipt, or original source digest is adopted under a
new identity by this verifier.
"""
import hashlib,json
from pathlib import Path

def digest(p):
 if p.is_symlink() or not p.is_file() or p.resolve()!=p:raise ValueError('unsafe file '+str(p))
 return hashlib.sha256(p.read_bytes()).hexdigest()

def validate(root,snapshot,expected_live_launcher):
 root=Path(root).resolve(strict=True);snapshot=Path(snapshot).resolve(strict=True)
 if not isinstance(expected_live_launcher,str) or len(expected_live_launcher)!=64:raise ValueError('invalid successor launcher digest')
 rec=json.loads((snapshot/'SNAPSHOT.json').read_text());m=json.loads((root/'CODE_MANIFEST.json').read_text());d=json.loads((root/'DESIGN_FROZEN.json').read_text())
 if rec.get('schema')!='phase5a-original-generation-snapshot-v1' or rec.get('status')!='preserved' or d.get('source_sha256')!=m or rec.get('design_sha256')!=digest(root/'DESIGN_FROZEN.json'):raise ValueError('original design identity')
 if json.loads((snapshot/'CODE_MANIFEST.json').read_text())!=m:raise ValueError('snapshot manifest mismatch')
 for name,want in rec['evidence_sha256'].items():
  if digest(root/name)!=want or digest(snapshot/name)!=want:raise ValueError('original evidence changed '+name)
 live=root/'phase5a_runner';saved=snapshot/'runner';current={str(p.relative_to(live)) for p in (live/'src').iterdir()};expected={n for n in m if n.startswith('src/')}
 if current!=expected or {str(p.relative_to(saved)) for p in (saved/'src').iterdir()}!=expected:raise ValueError('source inventory changed')
 for name,want in m.items():
  if digest(saved/name)!=want:raise ValueError('original source changed '+name)
  live_want=expected_live_launcher if name=='launch.sh' else want
  if digest(live/name)!=live_want:raise ValueError('live source changed '+name)
 return {'status':'pass_generation_lineage','original_design_sha256':rec['design_sha256'],'original_launcher_sha256':m['launch.sh'],'successor_launcher_sha256':expected_live_launcher,'verified_source_count':len(m),'scientific_sources_changed':False}
