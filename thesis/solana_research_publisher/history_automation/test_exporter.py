import json,sqlite3,unittest
from unittest.mock import patch
from archive import test_collector
from archive.exporter import export

class ExporterTest(unittest.TestCase):
 def setUp(self):
  self.fixture=test_collector.CollectorTest('runTest');self.fixture.setUp();self.fixture.run_collect();self.root=self.fixture.root;self.path=self.root/'archive.sqlite';dest=sqlite3.connect(self.path);self.fixture.db.backup(dest);dest.close();self.out=self.root/'public'
 def tearDown(self):self.fixture.tearDown()
 def write(self):
  with patch('archive.exporter.shutil.disk_usage',return_value=type('Disk',(),{'free':50*1024**3})()):return export(self.path,self.out)
 def test_export_is_partitioned_deterministic_and_idempotent(self):
  self.assertEqual(self.write(),(1,2));manifest=json.loads((self.out/'manifest.json').read_text());self.assertEqual(manifest['observations'],1);self.assertEqual(len(manifest['partitions']),1);self.assertEqual(self.write(),(1,0))
 def test_sequence_and_time_gaps_are_reported(self):
  import hashlib
  db=sqlite3.connect(self.path);r=list(db.execute('select * from observations').fetchone());r[0]=3;payload=bytearray(r[5]);payload[8:16]=(601000).to_bytes(8,'little',signed=True);payload[16:24]=(601001).to_bytes(8,'little',signed=True);r[5]=bytes(payload);r[1]=hashlib.sha256(r[5]).hexdigest();r[6]=601000;r[8]=601001;db.execute('insert into observations values (?,?,?,?,?,?,?,?,?)',r);db.commit();db.close();self.write();m=json.loads((self.out/'manifest.json').read_text());self.assertEqual(m['sequence_gaps'],[[2,2]]);self.assertEqual(m['temporal_gaps'],1)
 def test_interrupted_atomic_replace_keeps_old_manifest(self):
  self.write();p=self.out/'manifest.json';before=p.read_bytes();old=json.loads(before);old['observations']=0;old_bytes=json.dumps(old).encode();p.write_bytes(old_bytes)
  with patch('archive.exporter.os.replace',side_effect=OSError('interrupted')):
   with self.assertRaises(OSError):self.write()
  self.assertEqual(p.read_bytes(),old_bytes);p.write_bytes(before)
if __name__=='__main__':unittest.main()
