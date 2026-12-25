"""Private compact Phase 5A archive; exact inventory and isolated verification.

Contract: SCIENCE_COMPLETE.json has status=pass; REPORT_VERIFIED.json has
status=pass and files mapping review-relative paths to SHA-256. Canonical
numeric data live in review/numeric/canonical.npz. No private source data,
checkpoint weights, individual orders or trade ledgers enter this archive.
"""
import hashlib,json,os,shutil,stat,subprocess,tempfile,zipfile
from pathlib import Path,PurePosixPath

NAME='phase5a_regime_gate_review_small.zip'

def sha_bytes(b):return hashlib.sha256(b).hexdigest()
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def verify_zip(path):
 with zipfile.ZipFile(path) as z:
  infos=z.infolist();names=[i.filename for i in infos]
  if len(names)!=len(set(names)) or z.testzip() is not None:raise ValueError('duplicate path or CRC error')
  if sum(i.file_size for i in infos)>128*1024*1024:raise ValueError('archive too large uncompressed')
  for i in infos:
   p=PurePosixPath(i.filename);mode=i.external_attr>>16
   if p.is_absolute() or '..' in p.parts or '\\' in i.filename or stat.S_ISLNK(mode) or i.file_size>32*1024*1024:raise ValueError('unsafe archive member '+i.filename)
  manifest=json.loads(z.read('MANIFEST.json'))
  if not isinstance(manifest,list) or len(manifest)!=len(names)-1 or {x['path'] for x in manifest}!=set(names)-{'MANIFEST.json'}:raise ValueError('manifest membership')
  if [x['path'] for x in manifest]!=sorted(x['path'] for x in manifest):raise ValueError('manifest ordering')
  for x in manifest:
   b=z.read(x['path'])
   if len(b)!=x['bytes'] or sha_bytes(b)!=x['sha256']:raise ValueError('manifest digest '+x['path'])
  return len(names)

def _atomic_json(path,data):
 p=path.with_suffix(path.suffix+'.tmp')
 if p.is_symlink() or path.is_symlink():raise ValueError('unsafe receipt')
 with p.open('w') as f:json.dump(data,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(p,path)

def run(root, *, guard_check):
 root=Path(root).resolve()
 if not callable(guard_check) or guard_check() is not True:raise RuntimeError('verified worker guard required')
 science=root/'SCIENCE_COMPLETE.json';report=root/'REPORT_VERIFIED.json'
 sc=json.loads(science.read_text());rp=json.loads(report.read_text())
 if sc.get('status')!='pass' or rp.get('status')!='pass':raise ValueError('scientific/report verification missing')
 marker=root/'SYNTHETIC_ONLY';run_tmp=Path(__file__).resolve().parents[2]/'tmp'
 fixture=(marker.is_file() and not marker.is_symlink() and marker.read_text()=='phase5a-synthetic-fixture-v1\n' and (root.is_relative_to(run_tmp) or root.is_relative_to(Path(tempfile.gettempdir()).resolve())))
 if bool(rp.get('synthetic_only'))!=fixture:raise ValueError('synthetic/prod archive mismatch')
 if (sc.get('scope')=='synthetic-only')!=fixture:raise ValueError('synthetic/prod science mismatch')
 if rp.get('design_sha256')!=sha(root/'DESIGN_FROZEN.json'):raise ValueError('report design binding')
 required=('REPORT.md','FEATURE_DICTIONARY.md','REPRODUCE.md','PROVENANCE.json','thesis/phase5a.tex','thesis/standalone.tex','thesis/phase5a.pdf','tables/linked_metrics.json','tables/linked_paths.json','tables/intervals.json','tables/trade_matching.json','tables/routing_room.json','tables/expert_banks.json','tables/states.json','numeric/canonical.npz')
 if not set(required)<=set(rp['files']):raise ValueError('report archive inventory incomplete')
 payload={}
 def add(name,path):
  p=PurePosixPath(name)
  if p.is_absolute() or '..' in p.parts or name in payload or path.is_symlink() or not path.is_file() or path.stat().st_size>32*1024*1024:raise ValueError('unsafe input '+name)
  payload[name]=path.read_bytes()
 for name in ('PROTOCOL.md','DESIGN_FROZEN.json','CODE_MANIFEST.json','CONFIG_FROZEN.json'):
  add(name,root/name)
 if fixture:add('SYNTHETIC_ONLY',root/'SYNTHETIC_ONLY')
 add('phase5a_runner/launch.sh',root/'phase5a_runner/launch.sh')
 for p in sorted([*(root/'phase5a_runner/src').glob('*.py'),*(root/'phase5a_runner/src').glob('*.c')]):
  add('phase5a_runner/src/'+p.name,p)
 verifier=root/'phase5a_runner/src/offline_verify5a.py';add('offline_verify5a.py',verifier)
 for rel,want in sorted(rp['files'].items()):
  q=PurePosixPath(rel)
  if q.is_absolute() or '..' in q.parts or any(x in q.name.lower() for x in ('ledger','checkpoint','orders','trades','forecast','market')):raise ValueError('private/non-review file '+rel)
  p=root/'review'/rel
  if p.is_symlink() or not p.is_file() or sha(p)!=want:raise ValueError('changed report input '+rel)
  add('numeric/canonical.npz' if rel=='numeric/canonical.npz' else 'review/'+rel,p)
 manifest=[{'path':n,'bytes':len(v),'sha256':sha_bytes(v)} for n,v in sorted(payload.items())]
 payload['MANIFEST.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
 target=root/NAME;tmp=root/(NAME+'.tmp')
 if target.is_symlink() or tmp.is_symlink():raise ValueError('unsafe archive target')
 if target.exists():
  with zipfile.ZipFile(target) as z:
   verify_zip(target)
   if set(z.namelist())!=set(payload) or any(z.read(n)!=b for n,b in payload.items()):raise ValueError('existing archive conflicts with verified inputs')
 else:
  if tmp.exists():raise ValueError('interrupted archive requires preservation before retry')
  with tmp.open('xb') as f:
   with zipfile.ZipFile(f,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,b in sorted(payload.items()):z.writestr(name,b)
   f.flush();os.fsync(f.fileno())
  verify_zip(tmp);os.replace(tmp,target)
 count=verify_zip(target)
 bwrap=shutil.which('bwrap')
 if not bwrap:raise RuntimeError('bubblewrap unavailable; independent archive verification required')
 workspace=Path(__file__).resolve().parents[4] if fixture else root.parent.parent
 venv=workspace/'experiments/macrohft_benchmark/.venv311'
 with tempfile.TemporaryDirectory(prefix='phase5a-offline-',dir=root/'tmp') as td:
  td=Path(td)
  with zipfile.ZipFile(target) as z:z.extractall(td)
  for n in ('_venv','_home','_tmp'):(td/n).mkdir()
  parent=os.readlink('/proc/self/ns/net')
  args=[bwrap,'--ro-bind','/','/','--bind',str(td),'/tmp','--ro-bind',str(venv),'/tmp/_venv','--tmpfs',str(workspace),'--unshare-net','--chdir','/tmp','--setenv','HOME','/tmp/_home','--setenv','TMPDIR','/tmp/_tmp','--setenv','MPLCONFIGDIR','/tmp/_tmp/mpl','--setenv','OPENBLAS_NUM_THREADS','1','--setenv','OMP_NUM_THREADS','1','--setenv','PHASE5A_PARENT_NETNS',parent,'--','/tmp/_venv/bin/python','-I','-B','/tmp/offline_verify5a.py']
  p=subprocess.run(args,capture_output=True,text=True,timeout=1800)
  if p.returncode:raise RuntimeError('isolated verification failed: '+p.stderr[-3000:])
  independent=json.loads(p.stdout.strip().splitlines()[-1])
  if independent.get('status')!='pass' or independent.get('network_isolated') is not True:raise ValueError('independent verifier not passed')
 result={'status':'pass','science_sha256':sha(science),'report_sha256':sha(report),'path':str(target),'bytes':target.stat().st_size,'sha256':sha(target),'members':count,'crc':True,'exact_manifest':True,'under_10_MiB':target.stat().st_size<10*1024*1024,'independent':independent,'limitations':independent['limitations']}
 _atomic_json(root/'ARCHIVE_VERIFIED.json',result);return result
