"""Verify source mismatch rejection and actual isolated WebSocket import."""
import json,sys,unittest,uuid
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
import trusted_vendor as v
class Tests(unittest.TestCase):
 def test_01_changed_vendor_binding_rejected(self):
  fixture=ROOT/'tmp/synthetic'/('vendor_test_'+uuid.uuid4().hex);fixture.mkdir(parents=True);record=json.loads((ROOT/'vendor_binding.json').read_text());name=next(iter(record['files']));record['files'][name]='0'*64;(fixture/'vendor_binding.json').write_text(json.dumps(record))
  with patch.object(v,'ROOT',fixture):
   with self.assertRaisesRegex(ValueError,'source changed'):v.ensure()
 def test_02_verified_actual_library_import(self):
  lib=v.ensure();self.assertEqual(lib.__version__,'15.0.1')
  from websockets.asyncio.client import connect
  self.assertTrue(callable(connect))
if __name__=='__main__':unittest.main()
