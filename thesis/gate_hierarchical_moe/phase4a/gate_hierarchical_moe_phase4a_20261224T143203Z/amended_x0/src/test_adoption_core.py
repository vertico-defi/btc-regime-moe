import hashlib,json,tempfile,unittest
from pathlib import Path
from adoption_core import UNCHANGED_FIT_SOURCES,verify_candidate,verify_design_pair,sha
class Adoption(unittest.TestCase):
 def test_binding_and_tamper(self):
  codes={k:'a'*64 for k in UNCHANGED_FIT_SOURCES};original={'status':'frozen_complete','pipeline_integrated':True,'code_sha256':codes,'protocol_sha256':'p','scientific_definition':{'epochs':300}};amended={**original,'code_sha256':dict(codes)};self.assertTrue(verify_design_pair(original,amended))
  with tempfile.TemporaryDirectory() as name:
   root=Path(name);(root/'checkpoints').mkdir();(root/'selected.npz').write_bytes(b'weights');(root/'checkpoints/epoch.pt').write_bytes(b'checkpoint');(root/'checkpoints/HEAD.json').write_text(json.dumps({'file':'epoch.pt','sha256':sha(root/'checkpoints/epoch.pt')}));(root/'COMMIT.json').write_text(json.dumps({'ident':{'training_sha256':'train','validation_sha256':'valid'},'selected_sha256':sha(root/'selected.npz')}));entry={'source_design_sha256':'source','condition':'X1','model':'E1','substantively_eligible_for_adoption':True,'commit_sha256':sha(root/'COMMIT.json'),'selected_sha256':sha(root/'selected.npz'),'checkpoint_sha256':sha(root/'checkpoints/epoch.pt'),'training_sha256':'train','validation_sha256':'valid'};audit={'status':'pass_audit_only','design_sha256':'source','entries':[entry]}
   old=root/'original_design.json';old.write_text(json.dumps(original));audit['design_sha256']=sha(old);auditfile=root/'audit.json';auditfile.write_text(json.dumps(audit));amended={**amended,'predecessor_design_sha256':sha(old),'evidence_sha256':{'x0_fit_adoption_audit.json':sha(auditfile)}};target=root/'synthetic_design.json';target.write_text(json.dumps(amended))
   self.assertEqual(verify_candidate(old,target,auditfile,entry,root,'train','valid')['status'],'verified_adoption')
   with self.assertRaises(ValueError):verify_candidate(old,target,auditfile,entry,root,'changed','valid')
   bad={**amended,'scientific_definition':{'epochs':299}}
   with self.assertRaises(ValueError):verify_design_pair(original,bad)
   with self.assertRaises(ValueError):verify_design_pair(original,{**amended,'versions':{'numpy':'changed'}})
   (root/'selected.npz').write_bytes(b'tamper')
   with self.assertRaises(ValueError):verify_candidate(old,target,auditfile,entry,root,'train','valid')
if __name__=='__main__':unittest.main()
