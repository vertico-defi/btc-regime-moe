import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase6a_runner/src'))
import design6a
class Design(unittest.TestCase):
 def test_no_real_fit_without_frozen_design(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError):design6a.verify(Path(d))
