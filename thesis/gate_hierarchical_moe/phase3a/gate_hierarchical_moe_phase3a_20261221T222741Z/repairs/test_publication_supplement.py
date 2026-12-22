"""Synthetic archive integrity tests for the publication supplement."""
import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
import phase3a_publication_watcher as watcher

def digest(data):return hashlib.sha256(data).hexdigest()
class SupplementTest(unittest.TestCase):
 def test_export_requires_verified_aggregate_bytes(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);review=root/'review';review.mkdir();(root/'CONFIG_FROZEN.json').write_text('{}\n')
   for name in watcher.FILES:
    if name!='EVALUATION_COMMIT.json':(review/name).write_text('aggregate\n')
   evaluation={'status':'pass','config_sha256':watcher.sha(root/'CONFIG_FROZEN.json'),'sha256':{name:watcher.sha(review/name) for name in watcher.FILES if name.endswith('.csv')}}
   (review/'EVALUATION_COMMIT.json').write_text(json.dumps(evaluation));records=[]
   for name in watcher.FILES:
    data=(review/name).read_bytes();records.append({'path':'review/'+name,'bytes':len(data),'sha256':digest(data)})
   archive=root/'phase3a_four_expert_review_small.zip'
   with ZipFile(archive,'w') as z:
    for row in records:z.write(root/row['path'],row['path'])
    z.writestr('MANIFEST.json',json.dumps(records))
   (root/'ARCHIVE_VERIFIED.json').write_text(json.dumps({'sha256':watcher.sha(archive),'crc':'pass','clean_extraction':'pass','offline_recomputation':'pass'}))
   with patch.object(watcher,'P',root),patch.object(watcher.phase3a_package,'audit',return_value=len(records)):
    self.assertEqual(watcher.verify_inputs(),watcher.sha(archive))
    (review/'routing.csv').write_text('tampered\n')
    with self.assertRaisesRegex(ValueError,'differs from verified archive'):watcher.verify_inputs()
 def test_aggregate_allowlist_excludes_private_records(self):
  names=set(watcher.FILES)
  self.assertTrue({'routing.csv','diversity.csv','influence.csv','context.csv','U_reproduction.csv','historical_controls.csv'}.issubset(names))
  self.assertTrue(names.isdisjoint({'daily_returns.csv.gz','mean_daily_equity.csv','first_divergence.csv','single_day_influence.csv'}))
if __name__=='__main__':unittest.main()
