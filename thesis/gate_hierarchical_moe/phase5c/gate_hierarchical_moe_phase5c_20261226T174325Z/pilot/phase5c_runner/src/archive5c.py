"""Build and independently verify the compact Phase 5C review archive."""
import io,json,os,stat,subprocess,tempfile,zipfile
from pathlib import Path,PurePosixPath
import freeze5c,parent_audit5c as auth,production5c,scope5c,store5c
NAME='phase5c_e5_neutral_control_review_small.zip'
def safe_extract(path,target):
 with zipfile.ZipFile(path) as z:
  info=z.infolist();names=[x.filename for x in info]
  if len(names)!=len(set(names)) or 'MANIFEST.json' not in names or len(names)>2000 or sum(x.file_size for x in info)>128*1024**2:raise ValueError('archive inventory')
  for item in info:
   p=PurePosixPath(item.filename);mode=(item.external_attr>>16)&0xffff
   if p.is_absolute() or p.as_posix()!=item.filename or any(x in ('.','..') for x in p.parts) or '\\' in item.filename or not stat.S_ISREG(mode) or item.flag_bits&1:raise ValueError('unsafe archive member')
  if z.testzip() is not None:raise ValueError('archive CRC')
  m=json.loads(z.read('MANIFEST.json'))
  if m.get('schema')!='phase5c-review-manifest-v1' or set(m['members'])!=set(names)-{'MANIFEST.json'}:raise ValueError('archive manifest inventory')
  for name,desc in m['members'].items():
   b=z.read(name)
   if desc!={'bytes':len(b),'sha256':store5c.sha(b)}:raise ValueError('archive member hash '+name)
  z.extractall(target)
 return len(names)
def run(root,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 design=freeze5c.verify(root);config_sha=production5c.config(root,design);science=root/'SCIENCE_COMPLETE.json';s=json.loads(science.read_text());report=json.loads((root/'review/REPORT_MANIFEST.json').read_text())
 expected_science='pass_phase5c_synthetic_science' if scope5c.fixture(root) else 'pass_phase5c_science'
 if s.get('status')!=expected_science or s.get('design_sha256')!=design or report.get('status')!='pass_report' or report.get('design_sha256')!=design:raise ValueError('scientific report not committed')
 files={}
 def add(name,path):
  p=PurePosixPath(name);path=Path(path).absolute()
  if p.is_absolute() or '..' in p.parts or name in files or path.is_symlink() or path.resolve()!=path or not path.is_file():raise ValueError('unsafe archive source')
  files[name]=path.read_bytes()
 for name in ('PROTOCOL.md','DESIGN_FROZEN.json','CONFIG_FROZEN.json','SCIENCE_COMPLETE.json'):add(name,root/name)
 if scope5c.fixture(root):add('SYNTHETIC_ONLY',root/'SYNTHETIC_ONLY')
 for name in report['files']:
  if auth.sha(root/name)!=report['sha256'][name]:raise ValueError('report file changed')
  add(name,root/name)
 add('review/REPORT_MANIFEST.json',root/'review/REPORT_MANIFEST.json');add('numeric/canonical.npz',root/'numeric/canonical/arrays.npz');add('numeric/scoring.npz',root/'numeric/scoring/arrays.npz')
 for name in ('PARENT_METADATA.json','INSPECTION_PRE_FREEZE_V2.json','INSPECTION_PRE_FREEZE_INDEPENDENT_V2.json','POSITIVE_CONTROLS.json','TRADE_POSITIVE_CONTROLS.json','ACCOUNT_LOCK.json'):
  add('receipts/'+name,root/'receipts'/name)
 for p in sorted((root/'phase5c_runner/src').glob('*.py')):add('source/'+p.name,p)
 for p in sorted((root/'tests').glob('*.py')):add('tests/'+p.name,p)
 add('source/launch.sh',root/'phase5c_runner/launch.sh');add('verify/offline_verify5c.py',root/'phase5c_runner/src/offline_verify5c.py')
 files['README.md']=b'Independent retrospective Phase 5C review. Run python -I -B verify/offline_verify5c.py . with NumPy and LaTeX available. The archive excludes raw quotes, minute forecasts and individual ledgers; it cannot reconstruct executions. Results are gross, zero-cost and conditional on the frozen models.\n'
 manifest={'schema':'phase5c-review-manifest-v1','members':{n:{'bytes':len(v),'sha256':store5c.sha(v)} for n,v in sorted(files.items())}};files['MANIFEST.json']=store5c.encode(manifest);out=io.BytesIO()
 with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9,allowZip64=True) as z:
  for name,data in sorted(files.items()):
   info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.create_system=3;info.external_attr=(stat.S_IFREG|0o600)<<16;z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 candidate=root/'review/candidates'/NAME;store5c.put_once(candidate,out.getvalue())
 with tempfile.TemporaryDirectory(prefix='phase5c-review-',dir=root/'tmp') as td:
  extracted=Path(td)/'review';extracted.mkdir();count=safe_extract(candidate,extracted);home=Path.home();venv=home/'.venvs/btc-spot-experts';conda=home/'miniconda3/envs/signlang'
  cmd=['bwrap','--unshare-all','--die-with-parent','--ro-bind','/usr','/usr','--ro-bind','/bin','/bin','--ro-bind','/lib','/lib','--ro-bind','/lib64','/lib64','--ro-bind','/etc','/etc','--dir','/var','--dir','/var/lib','--ro-bind','/var/lib/texmf','/var/lib/texmf','--dir','/home','--dir',str(home),'--dir',str(home/'.venvs'),'--ro-bind',str(venv),str(venv),'--dir',str(home/'miniconda3'),'--dir',str(home/'miniconda3/envs'),'--ro-bind',str(conda),str(conda),'--ro-bind',str(extracted),'/review','--tmpfs','/tmp','--proc','/proc','--dev','/dev','--chdir','/review','--setenv','HOME','/tmp','--setenv','PATH','/usr/bin:/bin','--',str(venv/'bin/python'),'-I','-B','/review/verify/offline_verify5c.py','/review']
  p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=900)
  if p.returncode:raise RuntimeError('independent archive verification failed: '+p.stderr[-5000:]+' '+p.stdout[-2000:])
  result=json.loads([x for x in p.stdout.splitlines() if x.strip()][-1])
  expected='pass_independent_phase5c_synthetic_review' if scope5c.fixture(root) else 'pass_independent_phase5c_review'
  if result.get('status')!=expected or result.get('intervals')!=36 or result.get('fault_injections')!='rejected':raise ValueError('incomplete independent review')
 final=root/'review/accepted'/NAME;store5c.put_once(final,candidate.read_bytes())
 if auth.sha(final)!=auth.sha(candidate):raise ValueError('final archive copy mismatch')
 receipt={'status':'pass_independent_synthetic_archive_verification' if scope5c.fixture(root) else 'pass_independent_archive_verification','design_sha256':design,'config_sha256':config_sha,'archive_sha256':auth.sha(final),'bytes':final.stat().st_size,'members':count,'crc':'pass','manifest':'pass','network_isolation':'bwrap-unshare-all','project_mount':'absent','independent':result,'under_10_mib':final.stat().st_size<10*1024**2};store5c.put_once(root/'ARCHIVE_VERIFIED.json',store5c.encode(receipt));candidate.unlink();return receipt
