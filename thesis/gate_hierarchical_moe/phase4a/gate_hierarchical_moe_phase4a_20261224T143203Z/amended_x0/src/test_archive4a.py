import hashlib,json,tempfile,unittest,zipfile
from pathlib import Path
from inputs4a import ROOT
from archive4a import check_zip,match_payload
class ArchiveFixture(unittest.TestCase):
 def test_manifest_and_tamper(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='synthetic-archive-') as name:
   p=Path(name)/'fixture.zip';data=b'synthetic review'
   def write(path,digest):
    with zipfile.ZipFile(p,'w') as z:
     z.writestr(path,data);z.writestr('MANIFEST.json',json.dumps([{'path':path,'bytes':len(data),'sha256':digest}]))
   write('report.txt',hashlib.sha256(data).hexdigest());self.assertEqual(check_zip(p),2)
   manifest=json.dumps([{'path':'report.txt','bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}]).encode()
   self.assertEqual(match_payload(p,{'report.txt':data,'MANIFEST.json':manifest}),2)
   with self.assertRaises(ValueError):match_payload(p,{'report.txt':b'changed','MANIFEST.json':manifest})
   write('report.txt','0'*64)
   with self.assertRaises(ValueError):check_zip(p)
   write('../escape',hashlib.sha256(data).hexdigest())
   with self.assertRaises(ValueError):check_zip(p)
