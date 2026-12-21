import hashlib,json,tempfile,unittest,zipfile
from pathlib import Path
from phase2_package import audit
class ArchiveTest(unittest.TestCase):
 def test_reject_unsafe_and_mismatch(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'a.zip';data=b'x';m=[{'path':'../escape','bytes':1,'sha256':hashlib.sha256(data).hexdigest()}]
   with zipfile.ZipFile(p,'w') as z:z.writestr('../escape',data);z.writestr('MANIFEST.json',json.dumps(m))
   with self.assertRaises(ValueError):audit(p)
   m=[{'path':'x','bytes':1,'sha256':'0'*64}]
   with zipfile.ZipFile(p,'w') as z:z.writestr('x',data);z.writestr('MANIFEST.json',json.dumps(m))
   with self.assertRaises(AssertionError):audit(p)
if __name__=='__main__':unittest.main()
