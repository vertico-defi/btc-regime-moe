import json,stat,sys,tempfile,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import archive5b,store5b
class Archive(unittest.TestCase):
 def make(self,p,name='file.txt',kind=stat.S_IFREG):
  data=b'fixture';m={'schema':'phase5b-review-manifest-v1','members':{name:{'bytes':len(data),'sha256':store5b.sha(data)}}}
  with zipfile.ZipFile(p,'w') as z:
   a=zipfile.ZipInfo(name);a.create_system=3;a.external_attr=(kind|0o600)<<16;z.writestr(a,data)
   b=zipfile.ZipInfo('MANIFEST.json');b.create_system=3;b.external_attr=(stat.S_IFREG|0o600)<<16;z.writestr(b,store5b.encode(m))
 def test_safe_paths_and_manifest(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p=root/'good.zip';self.make(p);out=root/'out';out.mkdir();self.assertEqual(archive5b._safe_extract(p,out),2);self.assertEqual((out/'file.txt').read_bytes(),b'fixture')
   for name in ('../escape','a//b','/absolute','a/./b','a\\b'):
    with self.assertRaises(ValueError):archive5b._name(name)
 def test_symlink_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);p=root/'bad.zip';self.make(p,'link',stat.S_IFLNK);out=root/'out';out.mkdir()
   with self.assertRaisesRegex(ValueError,'type'):archive5b._safe_extract(p,out)
if __name__=='__main__':unittest.main()
