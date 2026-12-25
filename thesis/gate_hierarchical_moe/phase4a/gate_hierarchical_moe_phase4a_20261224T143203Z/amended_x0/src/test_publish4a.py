import json,os,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from inputs4a import ROOT
from publish4a import DEST,verify_bytes,_redact
class PublicationFixture(unittest.TestCase):
 def test_amended_export_scope_and_stale_receipts(self):
  import publish4a as publisher
  from feature_stage4a import sha
  with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='synthetic-amended-') as name:
   root=Path(name);src=root/'phase4a_runner/src';src.mkdir(parents=True)
   def put(rel,obj):
    p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj));return sha(p)
   (root/'PROTOCOL.md').write_text('Synthetic publication only.\n')
   legacy='amendments/repair/AMENDMENT.json';old={'status':'frozen_complete','pipeline_integrated':True,'amendment_sha256':{legacy:put(legacy,{'synthetic':True})}}
   oldhash=put('DESIGN_FROZEN.json',old);file=src/'sample.py';file.write_text('v=1\n');put('CODE_MANIFEST.json',{'src/sample.py':sha(file)})
   with patch.object(publisher,'ROOT',root),patch.object(publisher,'ORIGINAL_DESIGN',oldhash):
    original=publisher.prepare('implementation')
    file.write_text('v=2\n');put('CODE_MANIFEST.json',{'src/sample.py':sha(file)})
    proposal='x0_amendment_proposal.json';plan=put(proposal,{'schema':'phase4a-implementation-amendment-v1','original_design_sha256':oldhash,'scientific_definition_changed':False})
    newhash=put('DESIGN_FROZEN.json',{**old,'predecessor_design_sha256':oldhash,'amendment_sha256':{'legacy':old['amendment_sha256'],proposal:plan}})
    seal='x0_amendment_seal.json';put(seal,{'status':'sealed','amended_design_sha256':newhash,'predecessor_design_sha256':oldhash,'proposal_sha256':plan})
    pilot='pilot/INTEGRATED_VERIFIED.json';summary={'status':'pass','canonical_accounts':22,'design_sha256':newhash,'aliases':{},'recovery':{}}
    put(pilot,summary);tree=publisher._tree('pilot')
    self.assertEqual({k:v for k,v in tree.items() if not k.startswith('amended_x0/')},original)
    self.assertEqual(tree['amended_x0/src/sample.py'],b'v=2\n');self.assertEqual(tree['src/sample.py'],b'v=1\n')
    for path in (proposal,seal,legacy,'EXPORT_MANIFEST.json'):self.assertIn('amended_x0/'+path,tree)
    self.assertEqual(publisher._tree('pilot'),tree)
    put(pilot,{**summary,'design_sha256':oldhash})
    with self.assertRaisesRegex(ValueError,'current design'):publisher._tree('pilot')
    put(pilot,{**summary,'recovery':{'changed':True}})
    with self.assertRaisesRegex(ValueError,'stale export'):publisher._tree('pilot')
    put(pilot,summary);put(seal,{'status':'sealed'})
    with self.assertRaisesRegex(ValueError,'amendment seal'):publisher._tree('pilot')

 def test_git_blob_lengths_and_tamper(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='synthetic-git-') as name:
   p=Path(name);subprocess.run(['git','init','-q',str(p)],check=True,capture_output=True)
   files={'short.txt':b'a','long.txt':b'this blob has a different length\n'}
   for k,v in files.items():
    q=p/DEST/k;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(v)
   subprocess.run(['git','add','--',DEST],cwd=p,check=True,capture_output=True)
   subprocess.run(['git','-c','user.name=Synthetic','-c','user.email=synthetic@example.invalid','commit','-qm','synthetic'],cwd=p,check=True,capture_output=True)
   verify_bytes(p,'HEAD',files)
   with self.assertRaises(ValueError):verify_bytes(p,'HEAD',{**files,'short.txt':b'x'})
 def test_redact_home(self):
  self.assertNotIn(str(Path.home()).encode(),_redact((str(Path.home())+'/private').encode()))
  for path in (ROOT/'phase4a_runner/src').glob('*.py'):_redact(path.read_bytes())
  with self.assertRaises(ValueError):_redact(b'/ho' b'me/another-user/private')

 def test_isolated_publication_preparation_and_remote_verification(self):
  import publish4a as publisher
  from feature_stage4a import sha
  with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='synthetic-publication-') as name:
   base=Path(name);fixture=base/'fixture';src=fixture/'phase4a_runner/src';src.mkdir(parents=True)
   (fixture/'PROTOCOL.md').write_text('Synthetic protocol only.\n');(fixture/'DESIGN_FROZEN.json').write_text(json.dumps({'status':'frozen_complete','pipeline_integrated':True,'scope':'synthetic-only'}))
   (src/'example.py').write_text('value = "synthetic-only"\n');(fixture/'CODE_MANIFEST.json').write_text(json.dumps({'src/example.py':sha(src/'example.py')}))
   remote=base/'remote.git';work=base/'working';verify=base/'fresh'
   env={**os.environ,'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_TERMINAL_PROMPT':'0','GIT_AUTHOR_NAME':'Synthetic','GIT_AUTHOR_EMAIL':'synthetic@example.invalid','GIT_COMMITTER_NAME':'Synthetic','GIT_COMMITTER_EMAIL':'synthetic@example.invalid'}
   def git(*args,cwd=None):
    return subprocess.run(['git',*map(str,args)],cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True).stdout.decode().strip()
   git('init','--bare','--initial-branch=main',remote);git('init','--initial-branch=main',work)
   (work/'README.md').write_text('Synthetic local repository.\n');git('add','README.md',cwd=work);git('commit','-qm','fixture base',cwd=work);git('remote','add','origin',remote,cwd=work);git('push','-q','origin','main',cwd=work)
   with patch.object(publisher,'ROOT',fixture),patch.object(publisher,'DEST','synthetic/thesis/'):
    payload=publisher.prepare('implementation');self.assertIn('EXPORT_MANIFEST.json',payload)
    self.assertEqual(publisher.prepare('implementation'),payload)
    for path,data in payload.items():
     target=work/'synthetic/thesis'/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    git('add','--','synthetic/thesis',cwd=work);git('commit','-qm','synthetic implementation',cwd=work);commit=git('rev-parse','HEAD',cwd=work);git('push','-q','origin','main',cwd=work)
    self.assertEqual(git('ls-remote','--heads',remote,'refs/heads/main').split()[0],commit)
    git('clone','-q','--branch','main',remote,verify);publisher.verify_bytes(verify,'HEAD',payload)
    with self.assertRaises(ValueError):publisher.verify_bytes(verify,'HEAD',{**payload,'PROTOCOL.md':b'tampered'})
