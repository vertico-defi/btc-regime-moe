"""Build a new correction review ZIP and verify it in an isolated environment."""
import hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import archive5a
from worker5a import Context
ctx=Context();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
seal=json.loads((HERE/'SOURCE_FROZEN_v2.json').read_text());prior=json.loads((ROOT/'synthesis_v2/review/ARCHIVE_VERIFIED.json').read_text());source=Path(prior['path'])
if seal['status']!='frozen_correction_source' or prior['status']!='pass_thesis_synthesis_archive' or sha(source)!=prior['sha256']:raise ValueError('archive provenance')
for n,h in seal['files'].items():
 if sha(HERE/n)!=h:raise ValueError('frozen correction source changed '+n)
archive5a.verify_zip(source)
with zipfile.ZipFile(source) as z:payload={n:z.read(n) for n in z.namelist() if n!='MANIFEST.json'}
files=('PROTOCOL_CORRECTION.md','SOURCE_FROZEN.json','SOURCE_FROZEN_v2.json','FAILURE_01.json','DIAGNOSIS.json','NUMERICAL_VERIFIED.json','annual_corrected.json','annual_corrected.csv','CORRECTION.md','INTERPRETATION.md','OPERATIONAL_AMENDMENT.md','annual_correction.tex','standalone.tex','standalone.pdf','REPORT_VERIFIED.json','INSPECTION_CASES.json','INSPECTION_COMPARE.json','INSPECTION_TIMES.json','INSPECTION_VERIFIED.json')+tuple(seal['files'])
for name in dict.fromkeys(files):
 p=HERE/name;dest='correction_v1/'+name
 if p.is_symlink() or not p.is_file() or dest in payload:raise ValueError('unsafe correction member '+name)
 payload[dest]=p.read_bytes()
payload['offline_correction5a.py']=(HERE/'offline_verify.py').read_bytes()
manifest=[{'path':n,'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for n,v in sorted(payload.items())];payload['MANIFEST.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
target=HERE/'phase5a_annual_correction_review_small.zip';tmp=HERE/'.correction_review.zip.tmp'
if target.exists() or tmp.exists():raise ValueError('preserve existing correction archive')
with tmp.open('xb') as f:
 with zipfile.ZipFile(f,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,b in sorted(payload.items()):z.writestr(n,b)
 f.flush();os.fsync(f.fileno())
archive5a.verify_zip(tmp);os.replace(tmp,target);count=archive5a.verify_zip(target)
with tempfile.TemporaryDirectory(prefix='phase5a-correction-review-',dir=ROOT/'tmp') as td:
 td=Path(td)
 with zipfile.ZipFile(target) as z:z.extractall(td)
 for n in ('_venv','_home','_tmp'):(td/n).mkdir()
 bwrap=shutil.which('bwrap');venv=ROOT.parent/'macrohft_benchmark/.venv311';net=os.readlink('/proc/self/ns/net')
 if not bwrap:raise RuntimeError('bubblewrap unavailable')
 base=[bwrap,'--ro-bind','/','/','--dev','/dev','--bind',str(td),'/tmp','--ro-bind',str(venv),'/tmp/_venv','--tmpfs',str(ROOT.parent.parent),'--unshare-net','--chdir','/tmp','--setenv','HOME','/tmp/_home','--setenv','TMPDIR','/tmp/_tmp','--setenv','MPLCONFIGDIR','/tmp/_tmp/mpl','--setenv','OPENBLAS_NUM_THREADS','1','--setenv','OMP_NUM_THREADS','1','--setenv','PHASE5A_PARENT_NETNS',net,'--','/tmp/_venv/bin/python','-I','-B']
 names=('offline_verify5a.py','offline_aggregate5a.py','offline_score5a.py','offline_report5a.py','offline_weight5a.py','offline_weight_report5a.py','offline_forecast5a.py','offline_routing_report5a.py','offline_synthesis5a.py','offline_correction5a.py');outputs={}
 for name in names:
  if not ctx.guard():raise RuntimeError('guard lost')
  p=subprocess.run([*base,'/tmp/'+name],capture_output=True,text=True,timeout=1800)
  if p.returncode:raise RuntimeError(name+' failed: '+p.stderr[-3000:])
  outputs[name]=json.loads(p.stdout.strip().splitlines()[-1])
 if any(not x['status'].startswith('pass') for x in outputs.values()) or outputs['offline_correction5a.py'].get('network_isolated') is not True or outputs['offline_correction5a.py'].get('latex_rebuilt') is not True:raise ValueError('offline verification incomplete')
result={'status':'pass_correction_archive','utc':datetime.now(timezone.utc).isoformat(),'path':str(target),'sha256':sha(target),'bytes':target.stat().st_size,'members':count,'crc':True,'exact_manifest':True,'network_isolated':True,'under_10_MiB':target.stat().st_size<10*1024*1024,'prior_archive_sha256':prior['sha256'],'source_freeze_sha256':sha(HERE/'SOURCE_FROZEN_v2.json'),'independent':outputs}
with (HERE/'ARCHIVE_VERIFIED.json').open('x') as out:json.dump(result,out,sort_keys=True,indent=2);out.write('\n')
print(json.dumps(result,sort_keys=True),flush=True)
