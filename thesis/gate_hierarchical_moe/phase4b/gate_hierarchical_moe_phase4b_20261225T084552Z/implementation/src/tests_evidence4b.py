"""Source-pinned guarded synthetic test evidence, separate from production data."""
import hashlib,json,os,re,subprocess,sys,tempfile,uuid
from pathlib import Path
import receipt4b

SCHEMA='phase4b-source-pinned-tests-v1'
def inventory(root):
 src=root/'phase4b_runner/src';launch=root/'phase4b_runner/launch.sh'
 if src.is_symlink() or src.resolve()!=src or not src.is_dir():raise ValueError('unsafe source inventory')
 files={p.name:receipt4b.sha(p) for p in sorted(src.glob('*.py'))}
 if not files or not any(name.startswith('test_') for name in files):raise ValueError('missing registered tests')
 return files,receipt4b.sha(launch)

def _identity(files,launch):
 return hashlib.sha256(json.dumps({'sources':files,'launcher_sha256':launch},sort_keys=True,separators=(',',':')).encode()).hexdigest()

def _path(root):return root/'receipts/tests/TESTS_VERIFIED.json'
def _read(p):
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe or missing test evidence')
 return json.loads(p.read_bytes())
def verify(root):
 root=Path(root).resolve(strict=True);p=_path(root);x=_read(p);files,launch=inventory(root)
 if x.get('schema')!=SCHEMA or x.get('status')!='pass' or x.get('scope')!='synthetic-only tests' or x.get('code_sha256')!=files or x.get('launcher_sha256')!=launch or x.get('source_inventory_sha256')!=_identity(files,launch) or not isinstance(x.get('tests'),int) or x['tests']<1 or x.get('skipped')!=0:raise ValueError('test evidence does not bind current source')
 log=root/x['log']
 if not isinstance(x.get('log'),str) or not x['log'].startswith('logs/tests_') or log.resolve()!=log or log.is_symlink() or not log.is_file() or receipt4b.sha(log)!=x['log_sha256']:raise ValueError('test evidence log changed')
 return {'path':str(p.relative_to(root)),'sha256':receipt4b.sha(p),'tests':x['tests']}

def _write_once(path,data):
 path.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
 if path.parent.resolve()!=path.parent or path.is_symlink():raise ValueError('unsafe test evidence path')
 if path.exists():
  if path.read_bytes()!=data:raise ValueError('conflicting test evidence')
  return
 fd,tmp=tempfile.mkstemp(prefix='.tests-',dir=path.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.link(tmp,path);fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
 finally:os.unlink(tmp)

def run(root,guard):
 root=Path(root).resolve(strict=True)
 if not callable(guard) or guard() is not True:raise RuntimeError('guarded test worker required')
 files,launch=inventory(root);identity=_identity(files,launch);p=_path(root)
 if p.exists():
  try:return verify(root)
  except ValueError:
   if (root/'DESIGN_FROZEN.json').exists():raise RuntimeError('frozen implementation requires documented amendment')
   old=root/'receipts/tests/previous';old.mkdir(mode=0o700,parents=True,exist_ok=True)
   if old.resolve()!=old or p.is_symlink():raise ValueError('unsafe previous test evidence')
   os.rename(p,old/(uuid.uuid4().hex+'.json'))
 args=[sys.executable,'-I','-B',str(root/'phase4b_runner/src/run_tests.py')]
 proc=subprocess.run(args,cwd=root/'phase4b_runner',capture_output=True,timeout=600,env=os.environ.copy())
 if guard() is not True:raise RuntimeError('lost guard during source tests')
 text=(proc.stdout+b'\n'+proc.stderr).decode('utf8','replace');log=root/'logs'/('tests_'+identity+'_'+uuid.uuid4().hex+'.log')
 _write_once(log,text.encode())
 if proc.returncode:raise RuntimeError('source test suite failed: '+str(log))
 match=re.search(r'^Ran (\d+) tests? in [^\n]+$',text,re.MULTILINE)
 if not match or int(match.group(1))<1 or re.search(r'\bskipped\s*=',text,re.IGNORECASE) or not re.search(r'^OK\s*$',text,re.MULTILINE):raise ValueError('test summary missing, failed or skipped')
 if inventory(root)!=(files,launch):raise ValueError('source changed during tests; rerun required')
 result={'schema':SCHEMA,'status':'pass','scope':'synthetic-only tests','tests':int(match.group(1)),'skipped':0,'code_sha256':files,'launcher_sha256':launch,'source_inventory_sha256':identity,'log':str(log.relative_to(root)),'log_sha256':receipt4b.sha(log)}
 _write_once(p,(json.dumps(result,sort_keys=True,allow_nan=False)+'\n').encode())
 return verify(root)
