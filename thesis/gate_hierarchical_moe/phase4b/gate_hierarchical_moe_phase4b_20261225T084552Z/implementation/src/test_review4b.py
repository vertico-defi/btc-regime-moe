"""Synthetic-only report test; no production artifacts or network access."""
import json,os,tempfile,unittest,shutil
from pathlib import Path
import numpy as np
import cross_keys,linked4b,review4b,archive4b,fixture_guard4b
class ReviewFixture(unittest.TestCase):
 def test_report_and_real_control_boundary(self):
  # This is not a scheduler rehearsal or a scientific completion receipt.
  with tempfile.TemporaryDirectory(prefix='phase4b-report-test-') as td:
   root=Path(td).resolve();(root/'SYNTHETIC_ONLY').write_text('phase4b-synthetic-fixture-v1\n');(root/'DESIGN_FROZEN.json').write_text('{"fixture":true}\n')
   rng=np.random.default_rng(77);records=[]
   for k in cross_keys.KEYS:
    dates=linked4b.DATES[linked4b.PARTS[k.fold-1]];daily=rng.normal(.0001,.001,size=len(dates)).astype('float64')
    wealth=np.r_[1.,np.cumprod(1+daily)];dd=float(np.max(1-wealth/np.maximum.accumulate(wealth)))
    ext=np.array([wealth.min(),wealth.max(),wealth[-1],dd,2.],dtype='float64')
    records.append(linked4b.Annual(k,dates,daily,ext,'4a' if k.inherited else '4b'))
   diag={'matching_totals':[dict(common_same=1,opposite=1,left_only=1,right_only=2,left_entries=3,right_entries=4)],'gate_stability':[dict(e=42,g=43,condition='X1',arm='A',mean_max_weight=.25,best_epoch=1)],'reliability':[dict(condition='X1',arm='A',mean_probability=.5,observed_rate=.5,count=10)],'trade_summary':[{'filled':1}],'expert_diversity':[{'correlation':.5}]}
   verify=fixture_guard4b.valid
   result=review4b.report(root,records,diag,guard_check=verify,synthetic_only=True)
   self.assertEqual(result['counts'],dict(annual_accounts=108,linked_accounts=36,daily=39456,contrasts=20,intervals=60))
   self.assertTrue((root/'review/thesis/phase4b.pdf').is_file())
   self.assertEqual(len(json.loads((root/'review/tables/intervals.json').read_text())),60)
   # Synthetic receipts and artifacts are confined to this private fixture.
   (root/'PROTOCOL.md').write_text('synthetic protocol only\n')
   (root/'CODE_MANIFEST.json').write_text('{}\n')
   (root/'CONFIG_FROZEN.json').write_text('{}\n')
   (root/'SCIENCE_COMPLETE.json').write_text('{"status":"pass","scope":"synthetic-only"}\n')
   (root/'tmp').mkdir()
   src=root/'phase4b_runner/src';src.mkdir(parents=True)
   shutil.copyfile(Path(archive4b.__file__).parent/'offline_verify4b.py',src/'offline_verify4b.py')
   shutil.copyfile(Path(archive4b.__file__).parent/'pdf_layout4b.py',src/'pdf_layout4b.py')
   (root/'phase4b_runner/launch.sh').write_text('#!/bin/sh\nexit 0\n')
   receipt=archive4b.run(root,guard_check=verify)
   self.assertTrue(receipt['independent']['network_isolated'])
   self.assertEqual(receipt['independent']['intervals'],60)
   self.assertEqual(archive4b.verify_zip(root/archive4b.NAME),receipt['members'])
   with self.assertRaises(ValueError):review4b.report(root,records,{},guard_check=verify,synthetic_only=True)
if __name__=='__main__':unittest.main()
