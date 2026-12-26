import sys,tempfile,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase6a_runner/src'))
import store6a,training6a
class FitBinding(unittest.TestCase):
 def test_gains_and_C_forecast_sealed_before_final(self):
  with tempfile.TemporaryDirectory() as d:
   folder=Path(d)/'fold1';base={'design_sha256':'test-only','fold':1,'label_sha256':'labels','monthly_signal_sha256':['signals']};g={'global':[0.,0.,0.,0.,0.,0.]}
   store6a.commit(folder/'gains','phase6a_gains','fold1',base,g)
   cb={'design_sha256':'test-only','fold':1,'gains_commit_sha256':training6a.sha(folder/'gains/COMMIT.json'),'label_clock_source_sha256':'labels','monthly_signal_sha256':['signals'],'scope':'full_C_clock_pre_alpha_no_outcome_selection'}
   store6a.commit_arrays(folder/'C_forecast','phase6a_C_forecast','fold1',cb,{'timestamp':np.array([1,2],dtype=np.int64),'global_probability':np.array([.5,.5])})
   binding,gains,stream,_=training6a.fit_binding(1,base,folder);self.assertEqual(gains,g);self.assertEqual(len(stream['timestamp']),2);self.assertIn('C_forecast_commit_sha256',binding)
   (folder/'gains/payload.json').write_text('{}\n')
   with self.assertRaises(ValueError):training6a.fit_binding(1,base,folder)
