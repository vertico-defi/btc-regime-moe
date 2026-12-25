"""Build a second, immutable review ZIP with the verified inspector addendum."""
import hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import archive5a,hmmfit5a
from worker5a import Context


def main():
 ctx=Context(); original=json.loads((ROOT/'supplement/ARCHIVE_VERIFIED.json').read_text());verification=json.loads((HERE/'VERIFICATION.json').read_text())
 src=Path(original['path'])
 if original.get('status')!='pass' or hmmfit5a.sha(src)!=original['sha256'] or verification.get('status')!='pass_addendum_checks' or verification['design_sha256']!=hmmfit5a.sha(ROOT/'DESIGN_FROZEN.json'):raise ValueError('prior archive or inspector evidence changed')
 for name,digest in verification['source_sha256'].items():
  if hmmfit5a.sha(HERE/name)!=digest:raise ValueError('inspector source changed')
 archive5a.verify_zip(src)
 with zipfile.ZipFile(src) as z:payload={n:z.read(n) for n in z.namelist() if n!='MANIFEST.json'}
 for name in sorted([*verification['source_sha256'],'VERIFICATION.json','archive_worker5a.py','archive_guard5a.py','archive.sh']):
  path=HERE/name;dest='inspection/'+name
  if dest in payload or path.is_symlink() or not path.is_file():raise ValueError('unsafe inspector archive member')
  payload[dest]=path.read_bytes()
 manifest=[{'path':n,'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for n,v in sorted(payload.items())]
 payload['MANIFEST.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
 target=HERE/'phase5a_regime_gate_review_small.zip';tmp=HERE/'phase5a_regime_gate_review_small.zip.tmp'
 if target.exists() or tmp.exists() or target.is_symlink() or tmp.is_symlink():raise ValueError('archive target already exists; preserve before retry')
 with tmp.open('xb') as f:
  with zipfile.ZipFile(f,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
   for n,b in sorted(payload.items()):z.writestr(n,b)
  f.flush();os.fsync(f.fileno())
 archive5a.verify_zip(tmp);os.replace(tmp,target);count=archive5a.verify_zip(target)
 with tempfile.TemporaryDirectory(prefix='phase5a-inspection-review-',dir=ROOT/'tmp') as td:
  td=Path(td)
  with zipfile.ZipFile(target) as z:z.extractall(td)
  for n in ('_venv','_home','_tmp'):(td/n).mkdir()
  bwrap=shutil.which('bwrap');venv=ROOT.parent/'macrohft_benchmark/.venv311';net=os.readlink('/proc/self/ns/net')
  if not bwrap:raise RuntimeError('bubblewrap unavailable')
  base=[bwrap,'--ro-bind','/','/','--bind',str(td),'/tmp','--ro-bind',str(venv),'/tmp/_venv','--tmpfs',str(ROOT.parent.parent),'--unshare-net','--chdir','/tmp','--setenv','HOME','/tmp/_home','--setenv','TMPDIR','/tmp/_tmp','--setenv','MPLCONFIGDIR','/tmp/_tmp/mpl','--setenv','OPENBLAS_NUM_THREADS','1','--setenv','OMP_NUM_THREADS','1','--setenv','PHASE5A_PARENT_NETNS',net,'--','/tmp/_venv/bin/python','-I','-B']
  outputs={}
  for name in ('offline_verify5a.py','offline_aggregate5a.py'):
   if not ctx.guard():raise RuntimeError('guard lost')
   p=subprocess.run([*base,'/tmp/'+name],capture_output=True,text=True,timeout=1800)
   if p.returncode:raise RuntimeError(name+' failed: '+p.stderr[-3000:])
   outputs[name]=json.loads(p.stdout.strip().splitlines()[-1])
  if outputs['offline_verify5a.py'].get('status')!='pass' or outputs['offline_verify5a.py'].get('network_isolated') is not True or outputs['offline_aggregate5a.py'].get('status')!='pass_independent_contingency_reduction':raise ValueError('offline review failed')
 result={'status':'pass_addendum_archive','path':str(target),'sha256':hmmfit5a.sha(target),'bytes':target.stat().st_size,'members':count,'crc':True,'exact_manifest':True,'network_isolated':True,'under_10_MiB':target.stat().st_size<10*1024*1024,'prior_supplement_sha256':original['sha256'],'inspector_verification_sha256':hmmfit5a.sha(HERE/'VERIFICATION.json'),'independent':outputs}
 hmmfit5a._write_once(HERE/'ARCHIVE_VERIFIED.json',(json.dumps(result,sort_keys=True)+'\n').encode());print(json.dumps(result,sort_keys=True),flush=True)


if __name__=='__main__':main()
