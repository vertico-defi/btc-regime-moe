"""Synthetic consumer migration checks; never touches a live source."""
import copy,json,sqlite3,sys,unittest,uuid,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import publisher_v2_codec_fixture as c
import publisher_adapter_fixture as a
from account import Account
from publisher_migration_fixture import FixtureConsumer
class Tests(unittest.TestCase):
 def setUp(self):
  self.rows=[{'model_id':k,'upstream_seed':42,'position':0,'status':'available','equity':10000.,'initial_equity':10000.,'realized_pnl':0.,'unrealized_pnl':0.,'cumulative_return':0.,'max_drawdown':0.,'trades':0,'turnover':0,'last_inference_ms':100000} for k in c.ROSTER];self.s={'synthetic_fixture':True,'schema_version':2,'portfolio_count':5,'source_timestamp_ms':100000,'snapshot_timestamp_ms':100100,'last_inference_ms':100000,'portfolios':self.rows};self.consumer=FixtureConsumer()
 def test_separate_histories_and_idempotence(self):
  oldrows=[dict(self.rows[0],model_id=f'{a}.{s}',seed=s) for a in c.legacy.ARMS for s in (42,43,44)];old={'experiment_id':'gate-moe-forward','source_timestamp_ms':90000,'snapshot_timestamp_ms':100100,'last_inference_ms':90000,'portfolios':oldrows}
  a=c.legacy.encode(old);b=c.encode_fixture(self.s);self.assertEqual(self.consumer.ingest(a,synthetic_fixture=True)['count'],18);self.assertEqual(self.consumer.ingest(b,synthetic_fixture=True)['count'],5);self.assertEqual(self.consumer.ingest(b,synthetic_fixture=True)['status'],'synthetic_duplicate_ignored');self.assertEqual(len(self.consumer.histories['legacy']),1);self.assertEqual(len(self.consumer.histories['successor']),1)
 def test_conflict_and_nonfixture_fail(self):
  b=c.encode_fixture(self.s);self.consumer.ingest(b,synthetic_fixture=True);changed=copy.deepcopy(self.s);changed['portfolios'][0]['equity']=9999.
  with self.assertRaises(ValueError):self.consumer.ingest(c.encode_fixture(changed),synthetic_fixture=True)
  with self.assertRaises(ValueError):self.consumer.ingest(b)
 def test_synthetic_journal_to_v2_consumer(self):
  folder=a.ROOT/'tmp/synthetic'/('publisher_migration_'+uuid.uuid4().hex);folder.mkdir(parents=True);t=1672533000000;accounts={}
  for name in a.ROSTER:
   account=Account();account.last_ms=t;accounts[json.dumps(['five',name],separators=(',',':'))]=account.to_dict()
  signature={'scope':'synthetic','signature':{'roster':list(a.ROSTER)}};state={'timestamp_ms':t,'missed':0,'cohort_index':{'five':{'roster':list(a.ROSTER),'t0':t}},'accounts':accounts}
  db=sqlite3.connect(folder/'paper.sqlite3')
  try:
   db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY,v BLOB);CREATE TABLE ticks(t INTEGER,bid TEXT,ask TEXT);CREATE TABLE decisions(t INTEGER,payload BLOB);');db.executemany('INSERT INTO meta VALUES (?,?)',[('signature',json.dumps(signature).encode()),('checkpoint',zlib.compress(json.dumps(state).encode()))]);db.execute('INSERT INTO ticks VALUES (?,?,?)',(t,'99','101'));db.execute('INSERT INTO decisions VALUES (?,?)',(t,zlib.compress(json.dumps({'finished_ms':t}).encode())));db.commit()
  finally:db.close()
  snapshot=a.read_five_v2(folder)
  self.assertEqual(snapshot['portfolio_count'],5);snapshot['synthetic_fixture']=True
  wire=c.encode_fixture(snapshot);result=self.consumer.ingest(wire,synthetic_fixture=True)
  self.assertEqual(result['count'],5);self.assertEqual(result['cohort'],'successor')
  decoded=c.decode_fixture(wire);self.assertEqual([x['model_id'] for x in decoded['portfolios']],list(a.ROSTER))
  for original,restored in zip(snapshot['portfolios'],decoded['portfolios']):
   self.assertEqual(original['position'],restored['position']);self.assertEqual(original['trades'],restored['trades']);self.assertEqual(original['turnover'],restored['turnover'])
   if original['equity'] is None:self.assertIsNone(restored['equity'])
   else:self.assertLessEqual(abs(original['equity']-restored['equity']),1e-6)
if __name__=='__main__':unittest.main()
