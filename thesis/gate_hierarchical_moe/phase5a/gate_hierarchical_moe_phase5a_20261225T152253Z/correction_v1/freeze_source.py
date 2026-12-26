"""Freeze additive correction source after checking original and local evidence."""
import hashlib,json,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
from worker5a import Context
ctx=Context();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
manifest=read(ROOT/'CODE_MANIFEST.json');science=read(ROOT/'SCIENCE_COMPLETE.json')
for n,h in manifest.items():
 if sha(ROOT/'phase5a_runner'/n)!=h:raise ValueError('original source changed '+n)
for n,h in science['files'].items():
 if sha(ROOT/n)!=h:raise ValueError('original science changed '+n)
if len(manifest)!=88 or len(science['files'])!=402:raise ValueError('original inventory')
for file,status in (('DIAGNOSIS.json','pass_diagnosis_only'),('NUMERICAL_VERIFIED.json','pass_independent_numerical_reconciliation'),('REPORT_VERIFIED.json','pass_additive_correction_report'),('INSPECTION_VERIFIED.json','pass_operational_inspection_amendment_local')):
 if read(HERE/file)['status']!=status:raise ValueError('missing prerequisite '+file)
for name in ('test_numerics.py','test_inspector_hash.py'):
 if not ctx.guard():raise RuntimeError('lost guard')
 subprocess.run([sys.executable,'-I','-B',str(HERE/name)],check=True,timeout=60)
files=sorted([p.name for p in HERE.glob('*.py')]+['PROTOCOL_CORRECTION.md','OPERATIONAL_AMENDMENT.md','INTERPRETATION.md'])
if len(files)!=len(set(files)):raise ValueError('duplicate source')
result={'schema':'phase5a-correction-freeze-v1','status':'frozen_correction_source','utc':datetime.now(timezone.utc).isoformat(),'original_design_sha256':sha(ROOT/'DESIGN_FROZEN.json'),'original_manifest_sha256':sha(ROOT/'CODE_MANIFEST.json'),'correction_protocol_sha256':sha(HERE/'PROTOCOL_CORRECTION.md'),'scientific_definitions_changed':False,'original_launcher_modified':False,'files':{n:sha(HERE/n) for n in files},'evidence':{n:sha(HERE/n) for n in ('DIAGNOSIS.json','NUMERICAL_VERIFIED.json','REPORT_VERIFIED.json','INSPECTION_VERIFIED.json')}}
with (HERE/'SOURCE_FROZEN.json').open('x') as out:json.dump(result,out,sort_keys=True,indent=2);out.write('\n')
print(json.dumps({'status':result['status'],'source_files':len(files),'sha256':sha(HERE/'SOURCE_FROZEN.json'),'original_design_sha256':result['original_design_sha256']},sort_keys=True),flush=True)
