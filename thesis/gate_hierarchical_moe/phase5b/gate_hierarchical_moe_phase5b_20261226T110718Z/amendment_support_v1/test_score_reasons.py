import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import score_reasons_worker as m

class ScoreReasons(unittest.TestCase):
    def test_all_neutral_no_calls(self):
        d={'n':2,'tp':0,'fp':0,'fn':1,'tn':1,'calls':0,'log_loss':.693,'brier':.25,'accuracy':.5,'precision':None,'recall':0.,'f1':0.,'call_accuracy':None,'reliability':[{'count':0,'mean_probability':None,'observed_rate':None}]}
        r=m.binary_reasons(d)
        self.assertEqual(r['precision'],'no positive predictions')
        self.assertEqual(r['call_accuracy'],'no directional calls')
        self.assertEqual(r['reliability[0].mean_probability'],'empty reliability bin')
    def test_unexplained_null_is_rejected(self):
        d={'n':1,'tp':1,'fp':0,'fn':0,'tn':0,'calls':1,'log_loss':.1,'brier':.1,'accuracy':1.,'precision':None,'recall':1.,'f1':1.,'call_accuracy':1.,'reliability':[]}
        with self.assertRaises(ValueError):m.binary_reasons(d)
if __name__=='__main__':unittest.main()
