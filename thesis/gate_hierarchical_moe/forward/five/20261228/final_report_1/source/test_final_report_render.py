"""Synthetic final report rendering; never accesses live journals."""
import hashlib,json,sys,unittest,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import final_report_render as renderer
from test_final_report_metrics import data
from test_final_snapshot_reconcile import encoded
class Tests(unittest.TestCase):
 def prepare(self):
  root=HERE.parent/'tmp/synthetic'/('final_report_'+uuid.uuid4().hex);root.mkdir(mode=0o700,parents=True);snap=data();snap['source_code_sha256']={'account.py':'0'*64}
  for row in snap['rows']:row.update(side='FLAT',missing_midnights=0)
  raw=encoded(snap);(root/'final_snapshot.json').write_bytes(raw);manifest={'status':'private_final_snapshot_partial_verification_only','files':{'final_snapshot.json':hashlib.sha256(raw).hexdigest()}};(root/'MANIFEST.json').write_bytes(encoded(manifest));return root
 def test_render_compiles_and_reloads_private_tables(self):
  root=self.prepare();out=root/'report';result=renderer.render(root,out,scope='synthetic');self.assertEqual(result['status'],'draft_requires_independent_acceptance');self.assertEqual(result['accounts'],18);self.assertEqual(result['groups'],6);self.assertTrue((out/'original18_report.pdf').is_file());self.assertIn('No significance or superiority', (out/'original18_section.tex').read_text());manifest=json.loads((out/'REPORT_MANIFEST.json').read_text());self.assertEqual(manifest['files']['original18_report.pdf'],hashlib.sha256((out/'original18_report.pdf').read_bytes()).hexdigest())
  with self.assertRaisesRegex(ValueError,'existing report path'):renderer.render(root,out,scope='synthetic')
 def test_no_interim_report_is_misrepresented_as_final(self):
  root=self.prepare();p=root/'final_snapshot.json';snap=json.loads(p.read_bytes());snap['kind']='interim_not_final';raw=encoded(snap);p.write_bytes(raw);(root/'MANIFEST.json').write_bytes(encoded({'status':'private_final_snapshot_partial_verification_only','files':{'final_snapshot.json':hashlib.sha256(raw).hexdigest()}}))
  with self.assertRaisesRegex(ValueError,'unbound final snapshot'):renderer.render(root,root/'report',scope='synthetic')
  self.assertFalse((root/'report').exists())
if __name__=='__main__':unittest.main()
