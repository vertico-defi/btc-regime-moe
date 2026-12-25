"""Ensure successor copies change only their declared provenance bindings."""
import unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ORIG=HERE/'original_generation/runner/src'
class ExactDiffTests(unittest.TestCase):
 def test_publication_diff(self):
  old=(ORIG/'publish5a.py').read_text();target="  p=root/'phase5a_runner'/name";replacement="  p=(root/'inspection/successor/original_generation/runner/launch.sh') if name=='launch.sh' else root/'phase5a_runner'/name";self.assertEqual(old.count(target),1);self.assertEqual((HERE/'publish_candidate5a.py').read_text(),old.replace(target,replacement))
 def test_verifier_diff(self):
  old=(ORIG/'verify5a.py').read_text();a='import archive5a,guard4b,publish5a,stageplan5a';b='import archive5a,guard4b,stageplan5a\nimport publish_candidate5a as publish5a';c=" for name,digest in inventory.items():file(root,'phase5a_runner/'+name,digest)";d=" import bootstrap5a\n bootstrap5a.check(root)";self.assertEqual(old.count(a),1);self.assertEqual(old.count(c),1);self.assertEqual((HERE/'verify_candidate5a.py').read_text(),old.replace(a,b).replace(c,d))
if __name__=='__main__':unittest.main()
