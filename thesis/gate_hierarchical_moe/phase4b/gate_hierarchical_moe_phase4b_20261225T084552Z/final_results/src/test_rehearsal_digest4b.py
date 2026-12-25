"""Synthetic regression: rehearsal verifier must hash the proof, not a stage."""
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import archive4b,receipt4b,rehearsal4b,stageplan,tests_evidence4b
class RehearsalDigest(unittest.TestCase):
 def test_returned_digest_is_outer_proof(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td).resolve();fixture=root/'tmp'/'case';fixture.mkdir(parents=True);(fixture/'SYNTHETIC_ONLY').write_text('phase4b-synthetic-fixture-v1\n')
   def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj,sort_keys=True)+'\n')
   steps=[stageplan.Step('authenticate'),stageplan.Step('verify_final')];prior={}
   for step in steps:
    p=receipt4b._receipt(fixture,step);write(p,{'scope':'synthetic','step':step.name,'protocol_sha256':receipt4b.PROTOCOL,'dependencies':dict(prior),'artifacts':{}});prior[step.name]=receipt4b.sha(p)
   z=fixture/archive4b.NAME;z.write_bytes(b'fixture archive');write(fixture/'SYNTHETIC_TERMINAL.json',{'status':'pass_synthetic_terminal','scope':'synthetic-only'})
   write(fixture/'REPORT_VERIFIED.json',{'status':'pass','synthetic_only':True,'counts':{'annual_accounts':108,'linked_accounts':36,'daily':39456,'contrasts':20,'intervals':60}})
   write(fixture/'ARCHIVE_VERIFIED.json',{'status':'pass','sha256':receipt4b.sha(z),'members':1,'independent':{'network_isolated':True}})
   write(fixture/'publication/synthetic_git_receipt.json',{'status':'pass','network_isolated':True,'scope':'synthetic-only'})
   names={'terminal':'SYNTHETIC_TERMINAL.json','report':'REPORT_VERIFIED.json','archive':'ARCHIVE_VERIFIED.json','git':'publication/synthetic_git_receipt.json'}
   terminal={k:receipt4b.sha(fixture/v) for k,v in names.items()};source={'files':{},'launcher_sha256':'a'*64};tests='b'*64
   proof=root/rehearsal4b.REL;write(proof,{'schema':rehearsal4b.SCHEMA,'status':'pass','scope':'synthetic-only','source':source,'tests_sha256':tests,'fixture_root':'tmp/case','steps':prior,'terminal_artifacts':terminal})
   with patch.object(rehearsal4b,'_root',return_value=root),patch.object(rehearsal4b,'_source',return_value=source),patch.object(tests_evidence4b,'verify',return_value={'sha256':tests}),patch.object(stageplan,'PLAN',tuple(steps)),patch.object(archive4b,'verify_zip',return_value=1):
    result=rehearsal4b.verify(root)
   self.assertEqual(result['sha256'],receipt4b.sha(proof))
   self.assertNotEqual(result['sha256'],receipt4b.sha(receipt4b._receipt(fixture,steps[-1])))
if __name__=='__main__':unittest.main()
