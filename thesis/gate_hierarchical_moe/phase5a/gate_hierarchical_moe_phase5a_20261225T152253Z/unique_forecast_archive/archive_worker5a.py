"""Add unique-bank diagnostics to a new independently verified review ZIP."""
import hashlib,json,os,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import archive5a,hmmfit5a
from worker5a import Context

def main():
 ctx=Context();prior=json.loads((ROOT/'weight_addendum/final_review/ARCHIVE_VERIFIED.json').read_text());source=Path(prior['path']);v=json.loads((HERE/'VERIFIED.json').read_text())
 if prior.get('status')!='pass_state_weight_report_archive' or hmmfit5a.sha(source)!=prior['sha256'] or v.get('status')!='pass_unique_forecast_addendum' or hmmfit5a.sha(HERE/'unique_forecasts.json')!=v['output_sha256']:raise ValueError('prior archive or diagnostic changed')
 archive5a.verify_zip(source)
 with zipfile.ZipFile(source) as z:payload={n:z.read(n) for n in z.namelist() if n!='MANIFEST.json'}
 for name in ('README.md','VERIFIED.json','diagnostics5a.py','guard5a.py','run.sh','test_diagnostics5a.py','unique_forecasts.json','ROUTING_REPORT.md','routing_addendum.tex','routing_standalone.tex','routing_standalone.pdf','report5a.py','archive_worker5a.py','archive_guard5a.py','archive.sh'):
  p=HERE/name;dest='forecast_addendum/'+name
  if dest in payload or p.is_symlink() or not p.is_file():raise ValueError('unsafe diagnostic member')
  payload[dest]=p.read_bytes()
 payload['offline_forecast5a.py']=(HERE/'offline_forecast5a.py').read_bytes();payload['offline_routing_report5a.py']=(HERE/'offline_report5a.py').read_bytes()
 manifest=[{'path':n,'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for n,v in sorted(payload.items())];payload['MANIFEST.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
 directory=HERE/'review';directory.mkdir(mode=0o700,exist_ok=True);target=directory/'phase5a_regime_gate_review_small.zip';tmp=directory/'phase5a_regime_gate_review_small.zip.tmp'
 if target.exists() or tmp.exists() or target.is_symlink() or tmp.is_symlink():raise ValueError('archive target exists; preserve before retry')
 with tmp.open('xb') as f:
  with zipfile.ZipFile(f,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
   for n,b in sorted(payload.items()):z.writestr(n,b)
  f.flush();os.fsync(f.fileno())
 archive5a.verify_zip(tmp);os.replace(tmp,target);count=archive5a.verify_zip(target)
 with tempfile.TemporaryDirectory(prefix='phase5a-forecast-review-',dir=ROOT/'tmp') as td:
  td=Path(td)
  with zipfile.ZipFile(target) as z:z.extractall(td)
  for n in ('_venv','_home','_tmp'):(td/n).mkdir()
  bwrap=shutil.which('bwrap');venv=ROOT.parent/'macrohft_benchmark/.venv311';net=os.readlink('/proc/self/ns/net')
  if not bwrap:raise RuntimeError('bubblewrap unavailable')
  base=[bwrap,'--ro-bind','/','/','--dev','/dev','--bind',str(td),'/tmp','--ro-bind',str(venv),'/tmp/_venv','--tmpfs',str(ROOT.parent.parent),'--unshare-net','--chdir','/tmp','--setenv','HOME','/tmp/_home','--setenv','TMPDIR','/tmp/_tmp','--setenv','MPLCONFIGDIR','/tmp/_tmp/mpl','--setenv','OPENBLAS_NUM_THREADS','1','--setenv','OMP_NUM_THREADS','1','--setenv','PHASE5A_PARENT_NETNS',net,'--','/tmp/_venv/bin/python','-I','-B']
  outputs={}
  for name in ('offline_verify5a.py','offline_aggregate5a.py','offline_score5a.py','offline_report5a.py','offline_weight5a.py','offline_weight_report5a.py','offline_forecast5a.py','offline_routing_report5a.py'):
   if not ctx.guard():raise RuntimeError('guard lost')
   p=subprocess.run([*base,'/tmp/'+name],capture_output=True,text=True,timeout=1800)
   if p.returncode:raise RuntimeError(name+' failed: '+p.stderr[-3000:])
   outputs[name]=json.loads(p.stdout.strip().splitlines()[-1])
  expected={'offline_verify5a.py':'pass','offline_aggregate5a.py':'pass_independent_contingency_reduction','offline_score5a.py':'pass_offline_score_addendum','offline_report5a.py':'pass_offline_predictive_report','offline_weight5a.py':'pass_offline_state_weight_addendum','offline_weight_report5a.py':'pass_offline_state_weight_report','offline_forecast5a.py':'pass_offline_unique_forecast_addendum','offline_routing_report5a.py':'pass_offline_routing_report'}
  if any(outputs[n].get('status')!=s for n,s in expected.items()) or any(outputs[n].get('network_isolated') is not True for n in ('offline_verify5a.py','offline_report5a.py','offline_weight_report5a.py','offline_routing_report5a.py')):raise ValueError('offline review failed')
 result={'status':'pass_unique_forecast_archive','path':str(target),'sha256':hmmfit5a.sha(target),'bytes':target.stat().st_size,'members':count,'crc':True,'exact_manifest':True,'network_isolated':True,'under_10_MiB':target.stat().st_size<10*1024*1024,'prior_archive_sha256':prior['sha256'],'forecast_verification_sha256':hmmfit5a.sha(HERE/'VERIFIED.json'),'independent':outputs}
 hmmfit5a._write_once(directory/'ARCHIVE_VERIFIED.json',(json.dumps(result,sort_keys=True)+'\n').encode());print(json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':main()
