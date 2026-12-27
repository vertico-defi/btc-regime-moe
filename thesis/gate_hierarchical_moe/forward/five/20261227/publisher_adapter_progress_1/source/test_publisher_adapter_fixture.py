"""Synthetic legacy compatibility and five-account schema separation."""
import importlib.util,json,sqlite3,sys,unittest,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from account import Account
import publisher_adapter_fixture as a
class Tests(unittest.TestCase):
 def test_existing_v1_and_five_v2_remain_distinct(self):
  folder=ROOT/'tmp/synthetic'/('publisher_fixture_'+uuid.uuid4().hex);folder.mkdir();path=folder/'legacy.sqlite3';t=1672533000000;arms=['F','A','N','S','Nj','Aj'];accounts={}
  for arm in arms:
   for seed in (42,43,44):
    account=Account();account.last_ms=t;accounts[f'{arm}.{seed}']=account.to_dict()
  signature={'schema':1,'mode':'PAPER','fees':0,'arms':arms,'seeds':[42,43,44],'start':10000.0};checkpoint={'t':t,'missed':0,'accounts':accounts};db=sqlite3.connect(path)
  try:
   db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT);CREATE TABLE grid(t INTEGER PRIMARY KEY,bid TEXT,ask TEXT);CREATE TABLE minutes(t INTEGER PRIMARY KEY,data TEXT);')
   db.executemany('INSERT INTO meta VALUES (?,?)',[('signature',json.dumps(signature)),('checkpoint',json.dumps(checkpoint)),('started_utc','2023-01-01T00:00:00+00:00'),('first_decision_utc','2023-01-01T00:30:00+00:00')]);db.execute('INSERT INTO grid VALUES (?,?,?)',(t,'99','101'));db.execute('INSERT INTO minutes VALUES (?,?)',(t,json.dumps({'finished_ms':t+2})));db.commit()
  finally:db.close()
  v1=a.read_legacy_v1(path,now_ms=t+10);self.assertEqual(v1['portfolio_count'],18)
  spec=importlib.util.spec_from_file_location('legacy_codec_fixture',a.PUBLISHER/'codec.py');codec=importlib.util.module_from_spec(spec);spec.loader.exec_module(codec);wire=codec.encode(v1);self.assertEqual(len(wire),1256);self.assertEqual(len(codec.decode(wire)['portfolios']),18)
  r=json.loads((ROOT/'five_realtime_receipt.json').read_text());v2=a.read_five_v2(r['folder'],now_ms=t+200000)
  self.assertEqual(v2['portfolio_count'],5);self.assertEqual([x['model_id'] for x in v2['portfolios']],list(a.ROSTER));self.assertEqual(v2['schema_version'],2)
  with self.assertRaises(ValueError):codec.encode(v2)
 def test_live_and_external_paths_rejected(self):
  with self.assertRaises(ValueError):a.read_legacy_v1(ROOT.parent/'gate_moe_forward/paper_state/paper.sqlite3')
  with self.assertRaises(ValueError):a.read_five_v2('/tmp/not-an-allowed-fixture')
if __name__=='__main__':unittest.main()
