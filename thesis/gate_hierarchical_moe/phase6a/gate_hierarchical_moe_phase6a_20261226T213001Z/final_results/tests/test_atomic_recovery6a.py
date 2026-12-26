import sys,tempfile,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase6a_runner/src'))
import store6a
class InterruptedWrite(unittest.TestCase):
 def test_partial_fit_commit_resumes(self):
  with tempfile.TemporaryDirectory() as d:
   folder=Path(d)/'fit';binding={'source':'synthetic'};payload={'gain':.2}
   def fail():raise InterruptedError('simulated boundary')
   with self.assertRaises(InterruptedError):store6a.commit(folder,'fit','fold1',binding,payload,before_payload=fail)
   self.assertIsNone(store6a.verify(folder,'fit','fold1',binding));store6a.commit(folder,'fit','fold1',binding,payload);self.assertEqual(store6a.verify(folder,'fit','fold1',binding),payload)
 def test_partial_forecast_and_account_commit_resumes(self):
  for kind in ('forecast','account'):
   with tempfile.TemporaryDirectory() as d:
    folder=Path(d)/kind;binding={'source':'synthetic'};arrays={'x':np.array([1.,2.])}
    def fail():raise InterruptedError('simulated boundary')
    with self.assertRaises(InterruptedError):store6a.commit_arrays(folder,kind,'key',binding,arrays,before_payload=fail)
    self.assertIsNone(store6a.verify_arrays(folder,kind,'key',binding));store6a.commit_arrays(folder,kind,'key',binding,arrays);self.assertTrue(np.array_equal(store6a.verify_arrays(folder,kind,'key',binding)['x'],arrays['x']))
