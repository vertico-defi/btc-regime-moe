"""Authenticate reused source code against the original frozen research evidence."""
import hashlib,json,os,stat,zipfile
from pathlib import PurePosixPath
from inputs4a import ROOT,EX
from feature_stage4a import sha,atomic

def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('source verification requires guard')
 a=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z';d=EX/'gate_hierarchical_moe_phase3d_20261224T081945Z';archive=a/'phase3a_four_expert_review_small.zip';design=a/'DESIGN_FROZEN.json';science=d/'SCIENCE_COMPLETE.json'
 if sha(archive)!='054f84ff02bda6ecf940f793ae46f9e08f74fa67822bfda4687b6242672cba2c' or sha(design)!='00149c3db5fbbddd4aca0fa54b24ff975a4e561eb5dc74ebb5d0b92c969698a9' or sha(science)!='58a155ba0dc5cd3d8fa0853fc2bc0c7bb838c7abc931606e87a3afd0dfc60431':raise ValueError('historical source anchor mismatch')
 with zipfile.ZipFile(archive) as z:
  infos=z.infolist();names=[i.filename for i in infos]
  if len(set(names))!=len(names) or z.testzip() is not None:raise ValueError('invalid ZIP CRC or duplicate paths')
  for item in infos:
   p=PurePosixPath(item.filename);mode=item.external_attr>>16
   if p.is_absolute() or '..' in p.parts or '\\' in item.filename or stat.S_ISLNK(mode) or item.file_size>32*1024*1024:raise ValueError('unsafe ZIP member')
  manifest=json.loads(z.read('MANIFEST.json'))
  if len(manifest)!=len(names)-1 or {x['path'] for x in manifest}!=set(names)-{'MANIFEST.json'} or sum(i.file_size for i in infos)>128*1024*1024:raise ValueError('ZIP membership or size')
  for item in manifest:
   payload=z.read(item['path'])
   if len(payload)!=item['bytes'] or hashlib.sha256(payload).hexdigest()!=item['sha256']:raise ValueError('ZIP member mismatch')
  reused=json.loads(z.read('review/reused_code_hashes.json'))
 original_design=json.loads(design.read_text());original=original_design['code_sha256'];science_data=json.loads(science.read_text());d_design=d/'DESIGN_FROZEN.json'
 if sha(d_design)!=science_data['files']['DESIGN_FROZEN.json']:raise ValueError('Phase 3D design mismatch')
 prior=json.loads(d_design.read_text())['code'];entries={
  'mixture3a_reference.py':original['mixture.py'],
  'phase1_models_ref4a.py':original['phase1_models_ref.py'],
  'forecast_scoring4a.py':reused['forecast_scoring.py'],
  'simulator.py':original_design['source_inventory_sha256']['simulator.py'],
  'replay3d.py':prior['src/replay3d.py'],
  'test_replay3d.py':prior['src/test_replay3d.py']}
 for name,want in entries.items():
  if sha(ROOT/'phase4a_runner/src'/name)!=want:raise ValueError('reused code mismatch '+name)
 guard_source=d/'phase3d_runner/src/test_guard3d.py'
 if sha(guard_source)!=prior['src/test_guard3d.py']:raise ValueError('guard test provenance mismatch')
 adapted=guard_source.read_text().replace('import guard3d as g','import guard4a as g').replace('PHASE3D_GUARD_PID','PHASE4A_GUARD_PID')
 if (ROOT/'phase4a_runner/src/test_guard4a.py').read_text()!=adapted:raise ValueError('guard test adaptation mismatch')
 out={'status':'pass','phase3a_archive_members':len(manifest),'reused_code_sha256':entries,'scope':'copied source bytes and source evidence; adaptations require independent verification'}
 atomic('code_provenance.json',out);print(json.dumps(out),flush=True);return out
