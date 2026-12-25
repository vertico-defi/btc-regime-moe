"""Synthetic, local-only publication preparation tests; no GitHub contact."""
import hashlib,json,tempfile,unittest,subprocess
from pathlib import Path
import publish4b
class PublicationPreparation(unittest.TestCase):
 def fixture(self):
  t=tempfile.TemporaryDirectory(prefix='phase4b-git-test-',dir='/tmp');self.addCleanup(t.cleanup)
  root=Path(t.name)/'gate_hierarchical_moe_phase4b_20261225T084552Z';(root/'phase4b_runner/src').mkdir(parents=True)
  (root/'PROTOCOL.md').write_text('Synthetic protocol.\n');(root/'DESIGN_FROZEN.json').write_text(json.dumps({'status':'frozen_complete','pipeline_integrated':True}))
  code=root/'phase4b_runner/src/example.py';code.write_text('VALUE = 1\n');launch=root/'phase4b_runner/launch.sh';launch.write_text('#!/bin/sh\nexit 0\n')
  def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
  (root/'CODE_MANIFEST.json').write_text(json.dumps({'src/example.py':h(code),'launch.sh':h(launch)}));return root
 def test_snapshot_is_immutable_and_scoped(self):
  root=self.fixture();payload=publish4b.prepare(root,'implementation')
  self.assertEqual(publish4b.prepare(root,'implementation'),payload)
  manifest=json.loads(payload['EXPORT_MANIFEST.json']);self.assertEqual(manifest['status'],'incomplete');self.assertEqual(set(manifest['files'])|{'EXPORT_MANIFEST.json'},set(payload))
  allow=json.loads((root/'publication/implementation_allowlist.json').read_text());self.assertEqual(len(allow),len(payload));self.assertTrue(all('/phase4b/' in x for x in allow))
  p=root/'publication/snapshots/implementation/src/example.py';p.write_text('unexpected change')
  with self.assertRaisesRegex(ValueError,'snapshot'):publish4b.prepare(root,'implementation')
 def test_no_sensitive_or_private_fields(self):
  with self.assertRaises(ValueError):publish4b.safe_text(b'/ho' b'me/person/private',Path('/tmp/run'))
  with self.assertRaises(ValueError):publish4b._assert_aggregate({'rows':[{'timestamp':123}]})
  with self.assertRaises(RuntimeError):publish4b.publish(self.fixture(),'implementation',guard_check=lambda:False)
 def test_bad_inventory_rejected(self):
  root=self.fixture();(root/'CODE_MANIFEST.json').write_text('{"../secret":"not-a-hash"}')
  with self.assertRaises(ValueError):publish4b.prepare(root,'implementation')
 def test_daily_count_cannot_hide_a_private_array(self):
  self.assertEqual(publish4b._public_counts({'daily':39456})['daily_return_observations'],39456)
  for bad in ([1.,2.],True,-1,39455):
   with self.assertRaises(ValueError):publish4b._public_counts({'daily':bad})
  with self.assertRaises(ValueError):publish4b._assert_aggregate({'daily':[1.,2.]})
 def test_local_git_blob_verification(self):
  root=self.fixture();payload=publish4b.prepare(root,'implementation');repo=root/'fixture_checkout';repo.mkdir()
  def git(*args):return subprocess.check_output(['git',*args],cwd=repo,stderr=subprocess.PIPE).decode().strip()
  git('init','--initial-branch=main');git('config','user.name','Synthetic Fixture');git('config','user.email','fixture@example.invalid')
  prefix='synthetic/review/'
  for name,data in payload.items():
   target=repo/(prefix+name);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
  git('add','--','synthetic');git('commit','-m','synthetic fixture only');commit=git('rev-parse','HEAD')
  publish4b.verify_bytes(repo,commit,payload,prefix)
  wrong=dict(payload);wrong['PROTOCOL.md']=b'changed'
  with self.assertRaisesRegex(ValueError,'blob differs'):publish4b.verify_bytes(repo,commit,wrong,prefix)
if __name__=='__main__':unittest.main()
