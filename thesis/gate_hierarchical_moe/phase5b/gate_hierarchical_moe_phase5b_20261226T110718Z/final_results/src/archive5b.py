"""Create and independently verify the compact, private Phase 5B review ZIP."""
import io,json,os,stat,subprocess,tempfile,zipfile
from pathlib import Path,PurePosixPath
import fit_stage5b,report5b,store5b

NAME='phase5b_expert_complementarity_review_small.zip'
README='''# Independent Phase 5B review

Run `python -I -B verify/offline_verify5b.py .` from this extracted directory.
NumPy and a LaTeX installation are required. The verifier checks the manifest,
canonical year/seed/policy axes, all annual and linked economics, all 33 paired
bootstrap intervals, selected-expert alias, aggregate support and matching,
fault-injection sentinels, and recompiles the thesis section.

The compact evidence intentionally excludes historical quotes, minute streams,
full ledgers, checkpoints and credentials. It cannot independently reconstruct
features or executions; the source provenance and local receipts document those
separate checks. Results are retrospective, gross and conditional on the models.
'''
def _read(p):
 p=Path(p).absolute()
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing archive input')
 return json.loads(p.read_text())
def _name(name):
 p=PurePosixPath(name)
 if not isinstance(name,str) or not name or '\\' in name or p.is_absolute() or p.as_posix()!=name or any(x in ('.','..') for x in p.parts) or name.endswith('/'):raise ValueError('unsafe archive member')
 return name
def _members(root,design,guard):
 report=report5b.verify(root,design,guard);science=_read(root/'SCIENCE_COMPLETE.json');freeze=_read(root/'DESIGN_FROZEN.json');config=_read(root/'CONFIG_FROZEN.json')
 if science.get('status')!='pass_scientific_completion' or science.get('design_sha256')!=design or freeze.get('status')!='frozen_complete' or config.get('status')!='frozen_complete':raise ValueError('complete scientific evidence required')
 files={}
 def add(name,path):
  name=_name(name);path=Path(path).absolute()
  if name in files or path.is_symlink() or path.resolve()!=path or not path.is_file():raise ValueError('duplicate or unsafe archive input')
  files[name]=path.read_bytes()
 for name in ('PROTOCOL.md','DESIGN_FROZEN.json','CODE_MANIFEST.json','CONFIG_FROZEN.json','SCIENCE_COMPLETE.json'):add(name,root/name)
 add('numeric/canonical.npz',root/'numeric/canonical.npz')
 add('review/REPORT_MANIFEST.json',root/'review/REPORT_MANIFEST.json')
 for name in report['files']:add(name,root/name)
 src=root/'phase5b_runner/src'
 for p in sorted(src.iterdir()):
  if p.is_symlink() or not p.is_file() or p.suffix not in ('.py','.c'):raise ValueError('unsafe source inventory')
  add('source/'+p.name,p)
 add('source/launch.sh',root/'phase5b_runner/launch.sh');add('verify/offline_verify5b.py',src/'offline_verify5b.py')
 files['README.md']=README.encode()
 return files
def build(root,design,guard):
 root=Path(root).resolve(strict=True);files=_members(root,design,guard);manifest={'schema':'phase5b-review-manifest-v1','members':{n:{'bytes':len(v),'sha256':store5b.sha(v)} for n,v in sorted(files.items())}};files['MANIFEST.json']=store5b.encode(manifest)
 out=io.BytesIO()
 with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9,allowZip64=True) as z:
  for name,data in sorted(files.items()):
   info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.create_system=3;info.external_attr=(stat.S_IFREG|0o600)<<16;z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 data=out.getvalue();path=root/NAME;store5b.put_once(path,data);value={'status':'pass_archive_build','design_sha256':design,'science_sha256':fit_stage5b.bytes_sha(root/'SCIENCE_COMPLETE.json'),'archive_sha256':store5b.sha(data),'bytes':len(data),'members':len(files),'under_10_mib':len(data)<10*1024**2};store5b.put_once(root/'receipts/archive/BUILD.json',store5b.encode(value));return value
def _safe_extract(path,target):
 with zipfile.ZipFile(path) as z:
  info=z.infolist();names=[x.filename for x in info]
  if len(names)!=len(set(names)) or 'MANIFEST.json' not in names or any(_name(n)!=n for n in names) or len(info)>2000 or sum(x.file_size for x in info)>128*1024**2:raise ValueError('archive member inventory')
  for item in info:
   mode=(item.external_attr>>16)&0xffff
   if not stat.S_ISREG(mode) or item.flag_bits&1:raise ValueError('archive member type/encryption')
  if z.testzip() is not None:raise ValueError('archive CRC failure')
  manifest=json.loads(z.read('MANIFEST.json'))
  if manifest.get('schema')!='phase5b-review-manifest-v1' or set(manifest.get('members',{}))!=set(names)-{'MANIFEST.json'}:raise ValueError('archive manifest inventory')
  for name,desc in manifest['members'].items():
   content=z.read(name)
   if desc!={'bytes':len(content),'sha256':store5b.sha(content)}:raise ValueError('archive manifest hash '+name)
  z.extractall(target)
 return len(info)
def verify(root,design,guard,*,readonly=False):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('archive verification requires resource guard')
 path=root/NAME;build=_read(root/'receipts/archive/BUILD.json')
 if build.get('status')!='pass_archive_build' or build.get('design_sha256')!=design or build.get('archive_sha256')!=fit_stage5b.bytes_sha(path) or build.get('bytes')!=path.stat().st_size or build.get('science_sha256')!=fit_stage5b.bytes_sha(root/'SCIENCE_COMPLETE.json'):raise ValueError('archive build evidence changed')
 with tempfile.TemporaryDirectory(prefix='phase5b-review-',dir=root/'tmp') as td:
  extracted=Path(td)/'extracted';extracted.mkdir();count=_safe_extract(path,extracted)
  if count!=build['members']:raise ValueError('archive member count changed')
  home=Path.home();venv=home/'.venvs/btc-spot-experts';conda=home/'miniconda3/envs/signlang'
  cmd=['bwrap','--unshare-all','--die-with-parent','--ro-bind','/usr','/usr','--ro-bind','/bin','/bin','--ro-bind','/lib','/lib','--ro-bind','/lib64','/lib64','--ro-bind','/etc','/etc','--dir','/var','--dir','/var/lib','--ro-bind','/var/lib/texmf','/var/lib/texmf','--dir','/home','--dir',str(home),'--dir',str(home/'.venvs'),'--ro-bind',str(venv),str(venv),'--dir',str(home/'miniconda3'),'--dir',str(home/'miniconda3/envs'),'--ro-bind',str(conda),str(conda),'--ro-bind',str(extracted),'/review','--tmpfs','/tmp','--proc','/proc','--dev','/dev','--chdir','/review','--setenv','HOME','/tmp','--setenv','PATH','/usr/bin:/bin','--',str(venv/'bin/python'),'-I','-B','/review/verify/offline_verify5b.py','/review']
  p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=900)
  if p.returncode:raise RuntimeError('isolated archive verification failed: '+p.stderr[-5000:]+' '+p.stdout[-2000:])
  lines=[line for line in p.stdout.splitlines() if line.strip()];out=json.loads(lines[-1]) if lines else {}
  if out.get('status')!='pass_independent_offline_review' or out.get('annual_accounts')!=126 or out.get('linked_accounts')!=42 or out.get('intervals')!=33 or out.get('fault_injections')!='rejected' or out.get('latex')!='rebuilt':raise ValueError('incomplete independent archive verification')
 value={'status':'pass_independent_archive_verification','design_sha256':design,'archive_sha256':build['archive_sha256'],'bytes':build['bytes'],'members':count,'crc':'pass','safe_paths':'pass','manifest':'pass','network_isolation':'bwrap-unshare-all','project_mount':'absent','independent':out}
 if readonly:
  if _read(root/'ARCHIVE_VERIFIED.json')!=value:raise ValueError('archive verification receipt changed')
 else:store5b.put_once(root/'ARCHIVE_VERIFIED.json',store5b.encode(value))
 return value
