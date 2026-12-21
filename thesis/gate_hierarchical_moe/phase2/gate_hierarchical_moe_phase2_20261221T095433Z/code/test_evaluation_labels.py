import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import evaluation_labels as e
class EvaluationLabelTests(unittest.TestCase):
 def test_mask_before_outcome_access(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);(root/'data').mkdir();p=root/'data/phase0_corrected.csv';p.write_text('decision_utc_ms,eligible_at_t,label_observed,outcome\n'+''.join(f'{i*60000},1,1,{1 if i<10 else 9}\n' for i in range(20)))
   t=np.arange(20,dtype=np.int64)*60000
   with patch.object(e,'A',root),patch.object(e,'BASE',0),patch.object(e,'read_prefix',return_value=None):
    keep,obs,out=e.labels_for_purged(t,0,1200000)
   self.assertEqual(int(keep.sum()),10);self.assertEqual(len(out),10);self.assertTrue(obs.all());np.testing.assert_array_equal(out,np.ones(10,dtype=np.int8))
 def test_reserved_bound(self):
  with self.assertRaises(ValueError):e.labels_for_purged(np.array([e.STOP],dtype=np.int64),e.STOP,e.STOP+60000)
if __name__=='__main__':unittest.main()
