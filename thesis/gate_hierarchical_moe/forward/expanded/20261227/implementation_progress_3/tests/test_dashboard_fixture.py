import json,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from account import Account
from dashboard_fixture import open_database,sample
from journal import Journal
ROOT=Path(__file__).resolve().parents[1]

class DashboardTest(unittest.TestCase):
 def test_read_only_filter_and_scope(self):
  base=ROOT/'tmp/synthetic';base.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(dir=base) as d:
   folder=Path(d);j=Journal(folder,{'id':'viewer-test'},'synthetic');a=Account();a.step(100,'101');state={'timestamp_ms':100,'accounts':{'alpha':a.to_dict()},'decisions':0,'missed':0,'faulted':False};q={'bid':'100','ask':'102','bid_size':'1','ask_size':'1','exchange_ms':100,'receive_ms':100,'id':1};j.record(100,q,None,[],state,True)
   db=open_database(folder)
   try:
    self.assertEqual(sample(db,'alpha')['rows'][0]['equity'],10000.0);self.assertEqual(sample(db,'missing')['matched'],0)
    out=subprocess.check_output([sys.executable,'-I','-B',str(ROOT/'src/dashboard_fixture.py'),str(folder),'--filter','alpha']);self.assertEqual(json.loads(out)['matched'],1)
    with self.assertRaises(Exception):db.execute('DELETE FROM ticks')
   finally:db.close();j.close()
  with self.assertRaises(ValueError):open_database(ROOT.parent/'gate_moe_forward/paper_state')

if __name__=='__main__':unittest.main()
