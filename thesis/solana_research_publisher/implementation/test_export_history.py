import json
from pathlib import Path
import tempfile
import unittest
from codec import digest,encode
from export_history import export
from test_codec import sample

class ExportTests(unittest.TestCase):
 def test_recovery_does_not_remove_signature(self):
  snapshot=sample(); h=digest(encode(snapshot)).hex()
  with tempfile.TemporaryDirectory() as directory:
   p=Path(directory); source=p/'history'; target=p/'export'
   rows=[dict(snapshot=snapshot,sequence='1',hash=h,commit_signature='sig',finalized_slot='3'),dict(snapshot=snapshot,sequence='1',hash=h,recovered=True)]
   source.write_text(''.join(json.dumps(row)+'\n' for row in rows));export(source,target)
   row=json.loads(target.read_text())['observations'][0];self.assertEqual(row['signature'],'sig');self.assertEqual(row['finalized_slot'],'3')
   rows[-1]['commit_signature']='different';source.write_text(''.join(json.dumps(row)+'\n' for row in rows))
   with self.assertRaisesRegex(ValueError,'conflicting transaction'):export(source,target)
 def test_hash_mismatch(self):
  with tempfile.TemporaryDirectory() as directory:
   p=Path(directory);(p/'source').write_text(json.dumps(dict(snapshot=sample(),sequence='1',hash='00'))+'\n')
   with self.assertRaisesRegex(ValueError,'hash mismatch'):export(p/'source',p/'output')
if __name__=='__main__':unittest.main()
