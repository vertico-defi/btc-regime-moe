"""Synthetic design-integrity tests; no production artifact is modified."""
import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import core_stage_handlers4b as core
class Guard:
 def guard(self):return True
class CoreDesign(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name).resolve();src=self.root/'phase4b_runner/src';src.mkdir(parents=True);(src/'worker.py').write_text('pass\n');(self.root/'phase4b_runner/launch.sh').write_text('safe\n');(self.root/'evidence.json').write_text('{}\n')
  def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
  self.design={'status':'frozen_complete','scope':'synthetic-only','pipeline_integrated':True,'protocol_sha256':core.PROTOCOL,'code_sha256':{'worker.py':h(src/'worker.py')},'launcher_sha256':h(self.root/'phase4b_runner/launch.sh'),'evidence_sha256':{'evidence.json':h(self.root/'evidence.json')}}
  (self.root/'DESIGN_FROZEN.json').write_text(json.dumps(self.design));(self.root/'CODE_MANIFEST.json').write_text(json.dumps({'src/worker.py':self.design['code_sha256']['worker.py'],'launch.sh':self.design['launcher_sha256']}))
  with patch.object(core.context4b,'Parent',return_value=object()):self.handler=core.Core(self.root,Guard())
 def test_valid_and_changed_evidence(self):
  self.assertEqual(len(self.handler.design()),64);(self.root/'evidence.json').write_text('changed')
  with self.assertRaisesRegex(ValueError,'evidence changed'):self.handler.design()
 def test_incomplete_design_and_manifest_rejected(self):
  self.design['pipeline_integrated']=False;(self.root/'DESIGN_FROZEN.json').write_text(json.dumps(self.design))
  with self.assertRaisesRegex(ValueError,'missing frozen'):self.handler.design()
  self.design['pipeline_integrated']=True;(self.root/'DESIGN_FROZEN.json').write_text(json.dumps(self.design));(self.root/'CODE_MANIFEST.json').write_text('{}')
  with self.assertRaisesRegex(ValueError,'implementation changed'):self.handler.design()
 def test_real_design_requires_current_numerical_versions(self):
  self.design.pop('scope');(self.root/'DESIGN_FROZEN.json').write_text(json.dumps(self.design))
  with self.assertRaisesRegex(ValueError,'numerical environment'):self.handler.design()
  import platform,torch,scipy,pyarrow,pandas,matplotlib,numpy as np
  self.design['versions']={'python':platform.python_version(),'numpy':np.__version__,'torch':torch.__version__,'scipy':scipy.__version__,'pyarrow':pyarrow.__version__,'pandas':pandas.__version__,'matplotlib':matplotlib.__version__}
  (self.root/'DESIGN_FROZEN.json').write_text(json.dumps(self.design));self.assertEqual(len(self.handler.design()),64)
  self.design['versions']['numpy']='invalid';(self.root/'DESIGN_FROZEN.json').write_text(json.dumps(self.design))
  with self.assertRaisesRegex(ValueError,'numerical environment'):self.handler.design()
 def test_production_fixture_parent_cannot_be_injected(self):
  with self.assertRaises(ValueError):core.Core(self.root,Guard(),fixture_parent=object())
if __name__=='__main__':unittest.main()
