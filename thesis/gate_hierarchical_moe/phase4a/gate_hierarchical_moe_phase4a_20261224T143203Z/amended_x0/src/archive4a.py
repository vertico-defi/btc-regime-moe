"""Build and independently verify the compact Phase 4A review archive."""
import hashlib,io,json,os,shutil,stat,subprocess,sys,tempfile,zipfile
from pathlib import Path,PurePosixPath
import numpy as np
from inputs4a import ROOT,EX
from feature_stage4a import sha,atomic
from evaluation4a import _cell
from inference4a import KEYS

NAME='phase4a_feature_expansion_review_small.zip'

def check_zip(path):
 with zipfile.ZipFile(path) as z:
  infos=z.infolist();names=[x.filename for x in infos]
  if len(set(names))!=len(names) or z.testzip() is not None:raise ValueError('duplicate ZIP names or CRC failure')
  for item in infos:
   p=PurePosixPath(item.filename);mode=item.external_attr>>16
   if p.is_absolute() or '..' in p.parts or '\\' in item.filename or stat.S_ISLNK(mode) or item.file_size>32*1024*1024:raise ValueError('unsafe ZIP member')
  manifest=json.loads(z.read('MANIFEST.json'))
  if len(manifest)!=len(names)-1 or {x['path'] for x in manifest}!=set(names)-{'MANIFEST.json'} or sum(i.file_size for i in infos)>128*1024*1024:raise ValueError('ZIP membership or size failure')
  for item in manifest:
   data=z.read(item['path'])
   if len(data)!=item['bytes'] or hashlib.sha256(data).hexdigest()!=item['sha256']:raise ValueError('ZIP digest mismatch '+item['path'])
  return len(names)

def match_payload(path,payload):
 """Authenticate an existing archive against the currently verified inputs."""
 count=check_zip(path)
 with zipfile.ZipFile(path) as z:
  if set(z.namelist())!=set(payload):raise ValueError('existing archive membership differs from verified inputs')
  for name,data in payload.items():
   if hashlib.sha256(z.read(name)).digest()!=hashlib.sha256(data).digest():raise ValueError('existing archive content differs from verified inputs: '+name)
 return count

def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('archive requires guard')
 science=ROOT/'SCIENCE_COMPLETE.json';report=ROOT/'report_intermediate.json'
 if not science.is_file() or not report.is_file():raise RuntimeError('science and report receipts required')
 sc=json.loads(science.read_text());rp=json.loads(report.read_text())
 if sc.get('status')!='pass' or rp.get('status')!='pass_intermediate':raise ValueError('science or report not verified')
 for name,want in rp['files'].items():
  if sha(ROOT/'review'/name)!=want:raise ValueError('report file changed '+name)
 design=ROOT/'DESIGN_FROZEN.json';dh=sha(design);cells={(f,s):_cell(f,s,dh) for f in (1,2,3) for s in (42,43,44)}
 daily=np.concatenate([np.stack([cells[(f,s)][0].T for s in (42,43,44)],axis=1) for f in (1,2,3)],axis=0);ext=np.stack([np.stack([cells[(f,s)][1] for s in (42,43,44)]) for f in (1,2,3)])
 if daily.shape!=(1096,3,22) or ext.shape!=(3,3,22,5):raise ValueError('numeric review matrix shape')
 buffer=io.BytesIO();dates=(np.datetime64('2023-01-01')+np.arange(1096)).astype('datetime64[D]').astype(str)
 np.savez_compressed(buffer,daily=daily,extrema=ext,keys=np.array(['|'.join(k) for k in KEYS]),dates=dates,valid=np.ones(daily.shape,dtype=bool))
 payload={'numeric/canonical.npz':buffer.getvalue(),'offline_verify4a.py':(ROOT/'phase4a_runner/src/offline_verify4a.py').read_bytes()}
 support=json.loads((ROOT/'supervised_support.json').read_text());payload['supervised_support.json']=json.dumps({'records':[{'fold':r['fold'],'common_training_support':r['common_training_support']} for r in support['records']]},sort_keys=True).encode()
 # Only generated aggregate outputs, figure sources, and sanitized protocol/configuration are packed.
 extra=()
 if 'predecessor_design_sha256' in json.loads(design.read_text()):
  extra=('CODE_MANIFEST.json','x0_amendment_proposal.json','x0_amendment_seal.json')
  if not (ROOT/'review/diagnostics/x0_lineage.json').is_file():raise ValueError('missing X0 lineage')
 for rel in ('PROTOCOL.md','DESIGN_FROZEN.json','CONFIG_FROZEN.json','feature_summary.json')+extra:
  raw=(ROOT/rel).read_text();raw=raw.replace(str(ROOT),'<RUN>').replace(str(Path.home()),'<HOME>');payload[rel]=raw.encode()
 for p in (ROOT/'phase4a_runner/src').glob('*.py'):payload['phase4a_runner/src/'+p.name]=p.read_bytes()
 allowed={'REPORT.md','results_section.tex','standalone.tex','standalone.pdf','REPRODUCE.md','feature_dictionary.md','formula_registry.json','environment.json','count_ledger.json'}
 for p in (ROOT/'review').rglob('*'):
  if not p.is_file() or p.is_symlink():continue
  rel=p.relative_to(ROOT/'review').as_posix()
  if rel in allowed or (rel.startswith('tables/') and p.suffix in ('.csv','.json')) or (rel.startswith('figures/') and p.suffix=='.pdf') or (rel.startswith('diagnostics/') and p.suffix=='.json'):
   payload['review/'+rel]=p.read_bytes()
 manifest=[{'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()} for name,data in sorted(payload.items())]
 payload['MANIFEST.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode();target=ROOT/NAME;tmp=ROOT/(NAME+'.tmp')
 if target.is_symlink() or tmp.is_symlink():raise ValueError('unsafe archive path')
 if target.exists():
  members=match_payload(target,payload)
 else:
  if tmp.exists():
   try:members=match_payload(tmp,payload)
   except (ValueError,zipfile.BadZipFile,EOFError,KeyError,OSError,RuntimeError):
    import uuid
    quarantine=ROOT/(NAME+'.interrupted.'+uuid.uuid4().hex);os.replace(tmp,quarantine);members=None
  else:members=None
  if members is None:
   with tmp.open('xb') as raw:
    with zipfile.ZipFile(raw,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
     for name,data in sorted(payload.items()):z.writestr(name,data)
    raw.flush();os.fsync(raw.fileno())
   members=match_payload(tmp,payload)
  os.replace(tmp,target)
 # Hide the real workspace, bind the verified Python environment read-only, and isolate networking.
 bwrap=shutil.which('bwrap')
 if not bwrap:raise RuntimeError('bubblewrap unavailable for independent review isolation')
 with tempfile.TemporaryDirectory(prefix='phase4a-offline-',dir=ROOT/'tmp') as tmpdir:
  tmp_root=Path(tmpdir)
  with zipfile.ZipFile(target) as z:z.extractall(tmp_root)
  (tmp_root/'_venv').mkdir();(tmp_root/'_home').mkdir();(tmp_root/'_tmp').mkdir()
  venv=EX/'macrohft_benchmark/.venv311';python='/tmp/_venv/bin/python';parent=os.readlink('/proc/self/ns/net')
  args=[bwrap,'--ro-bind','/','/','--bind',str(tmp_root),'/tmp','--ro-bind',str(venv),'/tmp/_venv','--tmpfs',str(EX.parent),'--unshare-net','--chdir','/tmp','--setenv','HOME','/tmp/_home','--setenv','TMPDIR','/tmp/_tmp','--setenv','MPLCONFIGDIR','/tmp/_tmp/mpl','--setenv','OPENBLAS_NUM_THREADS','1','--setenv','OMP_NUM_THREADS','1','--setenv','PHASE4A_PARENT_NETNS',parent,'--',python,'-I','-B','/tmp/offline_verify4a.py']
  proc=subprocess.run(args,capture_output=True,text=True,timeout=1800)
  if proc.returncode:raise RuntimeError('independent isolated review failed: '+proc.stderr[-3000:])
  output=json.loads(proc.stdout.strip().splitlines()[-1])
  if output.get('status')!='pass' or not output.get('network_isolated'):raise ValueError('independent review did not pass')
 result={'status':'pass','science_sha256':sha(science),'archive':str(target),'bytes':target.stat().st_size,'sha256':sha(target),'members':members,'under_10_MiB':target.stat().st_size<10*1024*1024,'crc':True,'exact_manifest':True,'independent':output,'limitations':'Aggregate archive cannot reconstruct private L1 quotes, individual fills or trained checkpoints.'}
 atomic('ARCHIVE_VERIFIED.json',result);return result
