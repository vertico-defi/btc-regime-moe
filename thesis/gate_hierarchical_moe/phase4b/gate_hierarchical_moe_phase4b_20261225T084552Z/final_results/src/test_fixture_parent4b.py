"""Synthetic parent input path and archive bounds; no real market reads."""
import tempfile,unittest
from pathlib import Path
from cross_keys import Key
from fixture_parent4b import FixtureParent
class FixtureParentPaths(unittest.TestCase):
 def test_valid_npz_and_symlink_rejected(self):
  run=(Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase4b_20261225T084552Z').resolve(strict=True)
  with tempfile.TemporaryDirectory(prefix='input-safety-',dir=run/'tmp') as td:
   root=Path(td).resolve();(root/'SYNTHETIC_ONLY').write_text('phase4b-synthetic-fixture-v1\n')
   parent=FixtureParent(root,lambda:True);key=Key(1,42,42,'X1','A');d=parent._load(key)
   self.assertEqual(d['E_t'].shape,(20,));self.assertEqual(d['H'].shape,(8,21))
   p=parent._path(key);p.unlink();p.symlink_to('/dev/null')
   with self.assertRaisesRegex(ValueError,'unsafe synthetic input path'):parent._load(key)
