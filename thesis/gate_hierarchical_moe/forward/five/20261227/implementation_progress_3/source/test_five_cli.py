"""Exercise the real read-only CLI on the existing synthetic five-account run."""
import json,subprocess,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  r=json.loads((ROOT/'five_realtime_receipt.json').read_text());cls.folder=Path(r['folder'])
  if r['status']!='pass_synthetic_realtime_only' or cls.folder.parent!=ROOT/'tmp/synthetic':raise ValueError('invalid synthetic fixture')
 def run_cli(self,*args):
  p=subprocess.run([sys.executable,'-I','-B',str(HERE/'five_cli.py'),'--folder',str(self.folder),*args],capture_output=True,text=True,timeout=60)
  self.assertEqual(p.returncode,0,p.stderr);return p.stdout
 def test_dashboard_lists_five(self):
  out=self.run_cli('view')
  for k in ('VOL','NET','FIX','GATE','REG'):self.assertIn(k,out)
 def test_trace_has_weights_and_features(self):
  x=json.loads(self.run_cli('trace','--policy','GATE'));self.assertEqual(x['policy'],'GATE');self.assertIn('features',x);self.assertEqual(len(x['prediction']['weights']),4)
 def test_matched_report_handles_small_sample(self):
  x=json.loads(self.run_cli('report'));self.assertEqual(x['gate_minus_fix']['matched_days'],0);self.assertEqual(x['gate_minus_fix']['paired_decisions'],4);self.assertEqual(x['daily']['GATE']['sharpe_status'],'suppressed_fewer_than_30_returns')
if __name__=='__main__':unittest.main()
