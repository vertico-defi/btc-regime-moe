import json,shutil,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import receipt5b as r,stageplan5b as p
ROOT=Path(__file__).resolve().parents[2]
class Receipt(unittest.TestCase):
 def test_receipt_recovery_scope_and_tamper(self):
  (ROOT/'tmp').mkdir(exist_ok=True)
  with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='receipt-test-') as td:
   root=Path(td).resolve();(root/'SYNTHETIC_ONLY').write_text('phase5b-synthetic-fixture-v1\n');shutil.copyfile(ROOT/'PROTOCOL.md',root/'PROTOCOL.md');(root/'artifact').write_text('real fixture artifact')
   step=p.Step('expert',1,None,'E1');prior={'tests':'a'*64}
   def check(s,v,base):
    if (base/'artifact').read_text()!='real fixture artifact':raise ValueError('bad artifact')
   self.assertIsNone(r.read_verified(root,step,prior,scientific_check=check))
   h=r.commit(root,step,prior,artifacts=['artifact'],metadata={'fold':1},scientific_check=check)
   self.assertEqual(len(h),64);self.assertEqual(h,r.read_verified(root,step,prior,scientific_check=check))
   receipt=root/'receipts/stages/expert/fold1/E1.json';self.assertEqual(json.loads(receipt.read_text())['scope'],'synthetic')
   with self.assertRaises(ValueError):r.read_verified(root,step,{'tests':'b'*64},scientific_check=check)
   (root/'artifact').write_text('tamper')
   with self.assertRaises(ValueError):r.read_verified(root,step,prior,scientific_check=check)
 def test_unregistered_scope_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   with self.assertRaises(ValueError):r._scope(Path(td).resolve())
if __name__=='__main__':unittest.main()
