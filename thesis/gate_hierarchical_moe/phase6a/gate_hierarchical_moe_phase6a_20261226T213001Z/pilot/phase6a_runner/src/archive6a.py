"""Build and independently verify the compact Phase 6A review archive."""
import hashlib,io,json,os,re,stat,subprocess,tempfile,zipfile
from pathlib import Path,PurePosixPath
import production6a,scope6a,store6a
ROOT=Path(__file__).resolve().parents[2];NAME='phase6a_regime_specialization_review_small.zip'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def safe_extract(path,target):
 with zipfile.ZipFile(path) as z:
  info=z.infolist();names=[x.filename for x in info]
  if len(names)!=len(set(names)) or 'MANIFEST.json' not in names or len(names)>2000 or sum(x.file_size for x in info)>128*1024**2:raise ValueError('archive inventory')
  for item in info:
   p=PurePosixPath(item.filename);mode=(item.external_attr>>16)&0xffff
   if p.is_absolute() or p.as_posix()!=item.filename or any(x in ('.','..') for x in p.parts) or '\\' in item.filename or not stat.S_ISREG(mode) or item.flag_bits&1:raise ValueError('unsafe archive member')
  if z.testzip() is not None:raise ValueError('archive CRC')
  m=json.loads(z.read('MANIFEST.json'))
  if m.get('schema')!='phase6a-review-manifest-v1' or set(m['members'])!=set(names)-{'MANIFEST.json'}:raise ValueError('archive manifest inventory')
  for name,desc in m['members'].items():
   b=z.read(name)
   if desc!={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}:raise ValueError('archive hash '+name)
  z.extractall(target)
 return len(names)
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design,config=production6a.configuration();science=ROOT/'SCIENCE_COMPLETE.json';s=json.loads(science.read_text());report=json.loads((ROOT/'review/REPORT_MANIFEST.json').read_text())
 if s.get('status')!=('pass_phase6a_synthetic_science' if scope6a.fixture(ROOT) else 'pass_phase6a_science') or s.get('design_sha256')!=design or report.get('status')!=scope6a.status('pass_report') or report.get('design_sha256')!=design:raise ValueError('scientific report not committed')
 prior=ROOT/'ARCHIVE_VERIFIED.json'
 if prior.exists():
  v=json.loads(prior.read_text());p=ROOT/'review/accepted'/NAME
  if v.get('status')!=('pass_independent_synthetic_archive_verification' if scope6a.fixture(ROOT) else 'pass_independent_archive_verification') or v.get('design_sha256')!=design or sha(p)!=v['archive_sha256']:raise ValueError('stale archive receipt')
  return v
 files={};provenance={}
 def add(name,path):
  p=PurePosixPath(name);path=Path(path).absolute()
  if p.is_absolute() or '..' in p.parts or name in files or path.is_symlink() or path.resolve()!=path or not path.is_file():raise ValueError('unsafe archive source '+name)
  raw=path.read_bytes();data=raw
  if path.suffix.lower() in ('.py','.sh','.json','.md','.tex','.txt'):
   text=raw.decode('utf-8').replace(str(ROOT),'<RUN>').replace(str(Path.home()),'<HOME>').replace('<PROJECT_ROOT>','<PROJECT_ROOT>').replace('<DOWNLOADS>','<DOWNLOADS>')
   if '\x00' in text or re.search(r'/ho' r'me/[^/\s]+|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}',text):raise ValueError('private text in archive '+name)
   data=text.encode()
  files[name]=data;provenance[name]={'original_sha256':hashlib.sha256(raw).hexdigest(),'archive_sha256':hashlib.sha256(data).hexdigest(),'sanitized':raw!=data}
 for name in ('PROTOCOL.md','DESIGN_FROZEN.json','CODE_MANIFEST.json','CONFIG_FROZEN.json','SCIENCE_COMPLETE.json'):add(name,ROOT/name)
 if scope6a.fixture(ROOT):add('SYNTHETIC_ONLY',ROOT/'SYNTHETIC_ONLY')
 for name in report['files']:
  if sha(ROOT/name)!=report['sha256'][name]:raise ValueError('report file changed')
  add(name,ROOT/name)
 add('review/REPORT_MANIFEST.json',ROOT/'review/REPORT_MANIFEST.json');add('numeric/canonical.npz',ROOT/'numeric/canonical/arrays.npz');add('numeric/scoring.npz',ROOT/'numeric/scoring/arrays.npz')
 for name in (('FIXTURE_INPUTS.json','ACCOUNT_LOCK.json','SCORING_COMPLETENESS.json','DIAGNOSTICS_COMPLETENESS.json','POST_PRODUCTION_INSPECTION.json','REPORT_VISUAL_CHECK.json') if scope6a.fixture(ROOT) else ('OPERATIONAL_INCIDENT_ACCEPTED.json','PARENT_MANIFESTS.json','HMM_PARENT_BINDINGS.json','HMM_INDEPENDENT_FORWARD.json','HMM_EMISSION_AUDIT.json','SIGNAL_BINDINGS_SAMPLED.json','LABEL_SAMPLES.json','ORIGINAL_SCALES.json','F6_PARENT_CONTROL.json','F6_GRID_INDEPENDENT.json','BREAKOUT_PARITY.json','P5C_SHARPE_CONTROL.json','P5C_TIE_AUDIT.json','ACCOUNT_LOCK.json','SCORING_COMPLETENESS.json','DIAGNOSTICS_COMPLETENESS.json','POST_PRODUCTION_INSPECTION.json','REPORT_VISUAL_CHECK.json')):
  add('receipts/'+name,ROOT/'receipts'/name)
 for p in sorted((ROOT/'phase6a_runner/src').glob('*.py')):add('source/'+p.name,p)
 for p in sorted((ROOT/'tests').glob('*.py')):add('tests/'+p.name,p)
 add('source/launch.sh',ROOT/'phase6a_runner/launch.sh');add('verify/offline_verify6a.py',ROOT/'phase6a_runner/src/offline_verify6a.py')
 files['README.md']=b'Independent retrospective Phase 6A review. Run python -I -B verify/offline_verify6a.py . with NumPy and LaTeX available. The archive excludes raw market data, full forecast streams, checkpoints and individual ledgers; it cannot independently reconstruct executions or raw-data fitting. Results are gross, zero-cost and conditional on frozen models.\n';files['EXPORT_PROVENANCE.json']=(json.dumps(provenance,sort_keys=True,indent=2)+'\n').encode();manifest={'schema':'phase6a-review-manifest-v1','members':{n:{'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for n,v in sorted(files.items())}};files['MANIFEST.json']=store6a.encode(manifest);out=io.BytesIO()
 with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9,allowZip64=True) as z:
  for name,data in sorted(files.items()):
   info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.create_system=3;info.external_attr=(stat.S_IFREG|0o600)<<16;z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 candidate=ROOT/'review/candidates'/NAME;store6a.put_once(candidate,out.getvalue())
 with tempfile.TemporaryDirectory(prefix='phase6a-review-',dir=ROOT/'tmp') as td:
  extracted=Path(td)/'review';extracted.mkdir();count=safe_extract(candidate,extracted);home=Path.home();venv=home/'.venvs/btc-spot-experts';conda=home/'miniconda3/envs/signlang'
  cmd=['bwrap','--unshare-all','--die-with-parent','--ro-bind','/usr','/usr','--ro-bind','/bin','/bin','--ro-bind','/lib','/lib','--ro-bind','/lib64','/lib64','--ro-bind','/etc','/etc','--dir','/var','--dir','/var/lib','--ro-bind','/var/lib/texmf','/var/lib/texmf','--dir','/home','--dir',str(home),'--dir',str(home/'.venvs'),'--ro-bind',str(venv),str(venv),'--dir',str(home/'miniconda3'),'--dir',str(home/'miniconda3/envs'),'--ro-bind',str(conda),str(conda),'--ro-bind',str(extracted),'/review','--tmpfs','/tmp','--proc','/proc','--dev','/dev','--chdir','/review','--setenv','HOME','/tmp','--setenv','PATH','/usr/bin:/bin','--',str(venv/'bin/python'),'-I','-B','/review/verify/offline_verify6a.py','/review'];p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=900)
  if p.returncode:raise RuntimeError('independent archive verification failed: '+p.stderr[-5000:]+' '+p.stdout[-2000:])
  result=json.loads([x for x in p.stdout.splitlines() if x.strip()][-1])
  if result.get('status')!=('pass_independent_phase6a_synthetic_review' if scope6a.fixture(ROOT) else 'pass_independent_phase6a_review') or result.get('intervals')!=42 or result.get('fault_injections')!='rejected':raise ValueError('incomplete independent review')
 final=ROOT/'review/accepted'/NAME;store6a.put_once(final,candidate.read_bytes())
 if sha(final)!=sha(candidate):raise ValueError('archive copy mismatch')
 value={'status':'pass_independent_synthetic_archive_verification' if scope6a.fixture(ROOT) else 'pass_independent_archive_verification','design_sha256':design,'config_sha256':config,'archive_sha256':sha(final),'bytes':final.stat().st_size,'members':count,'crc':'pass','manifest':'pass','network_isolation':'bwrap-unshare-all','project_mount':'absent','independent':result,'under_10_mib':final.stat().st_size<10*1024**2};store6a.put_once(prior,store6a.encode(value));candidate.unlink();return value
